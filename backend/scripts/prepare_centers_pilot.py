"""Additive schema preparation and three draft records; credentials stay in memory."""
import hashlib
import argparse
import io
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(backend))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor
from pages.models import Page, PagePublication, SiteConfiguration, MedicalCenter, MedicalDepartment

cfg = settings.DATABASES['default']
parser = argparse.ArgumentParser()
parser.add_argument('--batch', choices=['pilot','territorial'], default='pilot')
batch = parser.parse_args().batch
if cfg['NAME'] != 'Website_BD' or str(cfg['HOST']) not in {'127.0.0.1','localhost'}:
    raise RuntimeError('This command is restricted to the local Website_BD.')

stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
outdir = backend.parent/'storage'/'backups'/('centers_'+batch+'_'+stamp)
outdir.mkdir(parents=True,exist_ok=False)
report = {'database':cfg['NAME'],'captured_at':datetime.now(timezone.utc).isoformat(),'success':False}

def fingerprint(readonly=True):
    with transaction.atomic():
        if readonly:
            with connection.cursor() as cursor:
                cursor.execute('SET TRANSACTION READ ONLY')
        result = {}
        for model in (Page,PagePublication,SiteConfiguration):
            rows = list(model.objects.order_by('pk').values())
            body = json.dumps(rows,sort_keys=True,ensure_ascii=False,default=str).encode('utf-8')
            result[model._meta.db_table] = {'count':len(rows),'sha256':hashlib.sha256(body).hexdigest()}
        return result

def write_report():
    (outdir/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding='utf-8')

try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT name FROM django_migrations WHERE app='pages' ORDER BY name")
        applied = [row[0] for row in cursor.fetchall()]
    allowed = {'0001_initial','0002_page_created_by','0003_mediaasset','0004_cms_page_schema','0005_medical_units','0006_department_slug_scope'}
    if '0004_cms_page_schema' not in applied or set(applied)-allowed:
        raise RuntimeError('Unexpected page schema; audit is required before applying this pilot.')
    report['migrations_before'] = applied
    report['pages_before'] = fingerprint()
    preview = io.StringIO()
    call_command('seed_centers_pilot',batch=batch,stdout=preview)
    report['preview'] = json.loads(preview.getvalue())
    existing_units = {model._meta.model_name: {str(row['id']): row for row in model.objects.values()}
                      for model in (MedicalCenter, MedicalDepartment)}
    pgbin = Path('C:/Program Files/PostgreSQL/17/bin')
    env = os.environ.copy()
    env.update(PGHOST=str(cfg['HOST']),PGPORT=str(cfg['PORT']),PGUSER=cfg['USER'],PGPASSWORD=cfg['PASSWORD'])
    dump = outdir/'Website_BD.before.dump'
    backup = subprocess.run([str(pgbin/'pg_dump.exe'),'--no-password','--format=custom','--file',str(dump),'--dbname',cfg['NAME']],
                            env=env,cwd=backend,capture_output=True)
    if backup.returncode or not dump.is_file() or not dump.stat().st_size:
        raise RuntimeError('Backup failed; no schema or data changes were attempted.')
    listing = subprocess.run([str(pgbin/'pg_restore.exe'),'--list',str(dump)],capture_output=True)
    if listing.returncode:
        raise RuntimeError('Backup listing could not be read; no changes were attempted.')
    report['backup'] = {'path':str(dump),'bytes':dump.stat().st_size,'sha256':hashlib.sha256(dump.read_bytes()).hexdigest(),
                        'archive_list_readable':True,'restore_rehearsal_performed':False}
    write_report()
    if batch == 'pilot':
        MigrationExecutor(connection).migrate([('pages','0006_department_slug_scope')])
    elif '0006_department_slug_scope' not in applied:
        raise RuntimeError('Existing medical directory schema is required.')
    stream = io.StringIO()
    from pages.cms_service import lock_site
    from django.contrib.auth import get_user_model
    account = get_user_model().objects.filter(groups__name='Administrator',is_active=True).first()
    if account is None:
        raise RuntimeError('An active CMS administrator is required for the directory lock.')
    with transaction.atomic():
        lock_site(account)
        call_command('seed_centers_pilot',batch=batch,apply=True,stdout=stream)
        for model in (MedicalCenter,MedicalDepartment):
            before = existing_units[model._meta.model_name]
            if {str(row['id']):row for row in model.objects.filter(pk__in=before).values()} != before:
                raise RuntimeError('Existing directory records changed; rolling back this batch.')
        if fingerprint(readonly=False) != report['pages_before']:
            raise RuntimeError('Pages changed during batch; rolling back this batch.')
    report['seed'] = json.loads(stream.getvalue())
    report['records'] = {
        'centers':list(MedicalCenter.objects.order_by('slug').values('id','title','slug','draft_revision','published_revision')),
        'departments':list(MedicalDepartment.objects.order_by('slug').values('id','title','slug','center_id','draft_revision','published_revision')),
    }
    report['pages_after'] = fingerprint()
    report['pages_unchanged'] = report['pages_before'] == report['pages_after']
    if not report['pages_unchanged']:
        raise RuntimeError('Page fingerprints changed; inspect report before any further action.')
    report['success'] = True
    write_report()
    print(json.dumps({'success':True,'created':len(report['seed']['created']),'skipped':len(report['seed']['skipped']),
        'published':0,'pages_unchanged':True,'report':str(outdir/'report.json')},ensure_ascii=True))
except Exception as error:
    report['error_type'] = type(error).__name__
    write_report()
    # No driver messages or connection strings are exposed in tool output.
    print(json.dumps({'success':False,'error_type':type(error).__name__,'report':str(outdir/'report.json')}))
    raise SystemExit(1)
