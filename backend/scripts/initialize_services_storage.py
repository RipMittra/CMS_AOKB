"""Backup and add empty service draft tables; preserve every existing table row."""
import hashlib, json, os, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
backend=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(backend));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.utils import translation
translation.activate('en')  # Avoid localized built-in field labels appearing as schema drift.
from django.conf import settings
from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.autodetector import MigrationAutodetector
from django.db.migrations.state import ProjectState
cfg=settings.DATABASES['default']
if cfg['NAME']!='Website_BD' or str(cfg['HOST']) not in ('127.0.0.1','localhost'):raise RuntimeError('Local Website_BD only.')
target=('pages','0011_service_publication_content')
executor=MigrationExecutor(connection)
if MigrationAutodetector(executor.loader.project_state(),ProjectState.from_apps(django.apps.apps)).changes(graph=executor.loader.graph):raise RuntimeError('Models and migrations differ.')
plan=executor.migration_plan([target])
if any(m.app_label!='pages' or m.name not in {'0007_service_drafts','0008_service_public_catalog','0009_service_instructions','0010_service_prices','0011_service_publication_content'} or backwards for m,backwards in plan):raise RuntimeError('Unexpected migration plan.')
stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S%f')
out=backend.parent/'storage/backups'/('services_storage_'+stamp);out.mkdir(parents=True,exist_ok=False)
report={'database':cfg['NAME'],'success':False,'migrations_applied':False}
existing_columns={}
def save(): (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
def tables():
    with connection.cursor() as c:
        c.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
        return [r[0] for r in c.fetchall()]
def fingerprint(names):
    result={}
    with connection.cursor() as c:
        for name in names:
            if name=='django_migrations':continue
            projection='row_to_json(t)::text'
            if name in existing_columns:
                projection="jsonb_build_array("+','.join('t.'+connection.ops.quote_name(column) for column in existing_columns[name])+")::text"
            c.execute('SELECT '+projection+' FROM public.'+connection.ops.quote_name(name)+' t')
            values=sorted(r[0] for r in c.fetchall())
            result[name]={'count':len(values),'sha256':hashlib.sha256(json.dumps(values,ensure_ascii=False).encode()).hexdigest()}
    return result
try:
    with transaction.atomic():
        with connection.cursor() as c:
            c.execute("SET LOCAL lock_timeout='5s'")
            c.execute("SELECT pg_advisory_xact_lock(hashtext('aokb_services_schema'))")
        before_tables=tables()
        with connection.cursor() as c:
            for table in before_tables:
                existing_columns[table]=[field.name for field in connection.introspection.get_table_description(c,table)]
        # Serialize writes during backup/comparison, without closing user sessions.
        with connection.cursor() as c:
            for name in before_tables:c.execute('LOCK TABLE public.'+connection.ops.quote_name(name)+' IN SHARE ROW EXCLUSIVE MODE')
        report['before']=fingerprint(before_tables)
        if plan:
            env=os.environ.copy();env.update(PGHOST=str(cfg['HOST']),PGPORT=str(cfg['PORT']),PGUSER=cfg['USER'],PGPASSWORD=cfg['PASSWORD'])
            pgbin=Path('C:/Program Files/PostgreSQL/17/bin');dump=out/'Website_BD.before.dump'
            command=subprocess.run([str(pgbin/'pg_dump.exe'),'--no-password','--format=custom','--file',str(dump),'--dbname',cfg['NAME']],env=env,capture_output=True,timeout=120)
            if command.returncode or not dump.exists() or not dump.stat().st_size:raise RuntimeError('Backup failed; no migration attempted.')
            if subprocess.run([str(pgbin/'pg_restore.exe'),'--list',str(dump)],capture_output=True,timeout=30).returncode:raise RuntimeError('Backup archive listing failed.')
            report['backup']={'file':str(dump),'bytes':dump.stat().st_size,'sha256':hashlib.sha256(dump.read_bytes()).hexdigest(),'archive_list_readable':True,'restore_rehearsal':False};save()
            executor.migrate([target]);report['migrations_applied']=True
        report['after_existing']=fingerprint(before_tables)
        if report['before']!=report['after_existing']:raise RuntimeError('Existing data changed; rolling back DDL.')
        added=sorted(set(tables())-set(before_tables))
        allowed_new={'pages_service','pages_service_categories','pages_servicecategory','pages_servicevariant','pages_servicelocation','pages_servicelocation_variants','pages_servicepublication','pages_pricelistrevision','pages_priceitem'}
        if not set(added)<=allowed_new:raise RuntimeError('Unexpected tables; rolling back DDL.')
        report['added_tables']=fingerprint(added)
        if any(row['count'] for row in report['added_tables'].values()):raise RuntimeError('Unexpected service records; rolling back DDL.')
    report['success']=True;save();print(json.dumps({'success':True,'existing_data_unchanged':True,'tables_added':added,'report':str(out/'report.json')},ensure_ascii=True))
except Exception as error:
    report['error']=type(error).__name__+': '+str(error);report['rolled_back']=True;save();raise
