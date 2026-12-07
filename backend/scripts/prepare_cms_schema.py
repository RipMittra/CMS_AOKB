"""Backup, restore rehearsal, schema constraints, then migrate the explicit target."""
import os
import sys
import json
import hashlib
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
import psycopg
from psycopg import sql
from django.conf import settings

cfg = settings.DATABASES['default']
if cfg['NAME'] != 'Website_BD':
    raise RuntimeError('This preparation is restricted to Website_BD.')
stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
clone = 'website_bd_cms_verify_' + stamp
outdir = backend.parent / 'storage' / 'backups' / ('cms_schema_' + stamp)
outdir.mkdir(parents=True, exist_ok=False)
report = {'target': cfg['NAME'], 'verification_database': clone, 'stages': [], 'tests': []}
def save():
    (outdir / 'preparation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
def stage(name):
    report['stages'].append(name)
    save()
    print(name, flush=True)
def connect(name=None, autocommit=False):
    return psycopg.connect(dbname=name or cfg['NAME'],user=cfg['USER'],password=cfg['PASSWORD'],
                           host=cfg['HOST'],port=cfg['PORT'],connect_timeout=5,autocommit=autocommit)
def inventory(name):
    with connect(name) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
            cur.execute("SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='r' ORDER BY c.relname")
            names = [r[0] for r in cur.fetchall()]
            result = {}
            for name in names:
                cur.execute(sql.SQL('SELECT count(*) FROM public.{}').format(sql.Identifier(name)))
                count = cur.fetchone()[0]
                cur.execute("SELECT column_name,data_type,udt_name,is_nullable,column_default FROM information_schema.columns WHERE table_schema='public' AND table_name=%s ORDER BY ordinal_position",(name,))
                columns = cur.fetchall()
                cur.execute("SELECT co.conname,pg_get_constraintdef(co.oid) FROM pg_constraint co JOIN pg_class c ON c.oid=co.conrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname=%s ORDER BY co.conname",(name,))
                result[name] = {'count':count,'columns':columns,'constraints':cur.fetchall()}
            return result
def command(args, env=None, log='commands.log'):
    cp = subprocess.run(args,env=env,cwd=backend,text=True,encoding='utf-8',errors='replace',capture_output=True)
    with (outdir/log).open('a',encoding='utf-8') as f:
        f.write(cp.stdout + cp.stderr)
    if cp.returncode:
        raise RuntimeError('Command failed; consult local log: ' + log)
def migrate(name, *args):
    env = os.environ.copy()
    env['POSTGRES_DB'] = name
    command([sys.executable,'-B','manage.py','migrate',*args,'--noinput'],env,log=name+'.log')
try:
    before = inventory(cfg['NAME'])
    expected_legacy = {'Blocks','Employees','Media_assets','News','Pages'}
    if set(before) != expected_legacy or any(t['count'] for t in before.values()):
        raise RuntimeError('Target differs from audited empty legacy schema; stop for a new audit.')
    report['before'] = before
    stage('Target preflight passed; five empty legacy tables confirmed')
    pgbin = Path('C:/Program Files/PostgreSQL/17/bin')
    env = os.environ.copy()
    env.update(PGHOST=str(cfg['HOST']),PGPORT=str(cfg['PORT']),PGUSER=cfg['USER'],PGPASSWORD=cfg['PASSWORD'])
    dump = outdir / 'Website_BD.before.dump'
    command([str(pgbin/'pg_dump.exe'),'--no-password','--format=custom','--file',str(dump),'--dbname',cfg['NAME']],env)
    report['backup_sha256'] = hashlib.sha256(dump.read_bytes()).hexdigest()
    report['backup_bytes'] = dump.stat().st_size
    stage('Full custom-format PostgreSQL backup created and hashed')
    with connect('postgres',autocommit=True) as conn:
        conn.execute(sql.SQL('CREATE DATABASE {} TEMPLATE template0 ENCODING {}').format(sql.Identifier(clone),sql.Literal('UTF8')))
    stage('Isolated verification database created')
    command([str(pgbin/'pg_restore.exe'),'--no-password','--exit-on-error','--dbname',clone,str(dump)],env)
    if inventory(clone) != before:
        raise RuntimeError('Backup restore verification mismatch')
    stage('Backup restored; tables, columns, constraints and row counts match')
    migrate(clone)
    stage('All migrations applied successfully to restored database')
    # All fixture data is rolled back; assertions exercise real PostgreSQL constraints.
    settings.DATABASES['default']['NAME'] = clone
    from django.db import connection, transaction, IntegrityError
    connection.close()
    from pages.models import Page, PagePublication, PagePlacementGrant, SiteConfiguration, CmsOperation
    from django.contrib.auth import get_user_model
    def rejects(name, fn):
        try:
            with transaction.atomic():
                fn()
        except IntegrityError:
            report['tests'].append(name)
        else:
            raise AssertionError('Constraint not enforced: '+name)
    with transaction.atomic():
        user = get_user_model().objects.create(username='schema_constraint_fixture')
        a = Page.objects.create(title='A',slug='a')
        b = Page.objects.create(title='B',slug='b')
        child = Page.objects.create(title='Child',slug='child',parent=a)
        Page.objects.create(title='Other child',slug='child',parent=b)
        report['tests'].append('same slug allowed under different parents')
        assert a.content == {'schemaVersion':2,'blocks':[]}
        report['tests'].append('version 2 document default')
        rejects('root slug uniqueness',lambda:Page.objects.create(title='Duplicate',slug='a'))
        rejects('sibling slug uniqueness',lambda:Page.objects.create(title='Duplicate',slug='child',parent=a))
        rejects('client UUID uniqueness',lambda:Page.objects.create(title='Duplicate',slug='uuid',client_id=a.client_id))
        rejects('positive draft revision',lambda:Page.objects.filter(pk=a.pk).update(draft_revision=0))
        rejects('direct parent cycle',lambda:Page.objects.filter(pk=a.pk).update(parent_id=a.pk))
        rejects('canonical slug',lambda:Page.objects.create(title='Bad',slug='BAD'))
        from django.db.models.deletion import ProtectedError
        try:
            a.delete()
        except ProtectedError:
            report['tests'].append('parent deletion protected')
        else:
            raise AssertionError('Parent deletion not protected')
        pub = dict(title='A',content=a.content,source_revision=1,published_at=datetime.now(timezone.utc),published_by=user)
        PagePublication.objects.create(page=a,path='/a/',is_active=False,**pub)
        rejects('inactive publication reserves path',lambda:PagePublication.objects.create(page=b,path='/a/',**pub))
        rejects('publication path canonical',lambda:PagePublication.objects.create(page=b,path='/Bad',**pub))
        rejects('publication version positive',lambda:PagePublication.objects.filter(page=a).update(publication_version=0))
        rejects('grant requires exactly one subject',lambda:PagePlacementGrant.objects.create(parent=a))
        SiteConfiguration.objects.create()
        rejects('site settings singleton',lambda:SiteConfiguration.objects.create(pk=2))
        import uuid
        op = dict(user=user,method='PATCH',resource='/api/cms/pages/1/',operation_id=uuid.uuid4(),payload_hash='0'*64)
        CmsOperation.objects.create(**op)
        rejects('operation key unique',lambda:CmsOperation.objects.create(**op))
        rejects('completed operation requires result metadata',lambda:CmsOperation.objects.filter(user=user).update(status='completed'))
        transaction.set_rollback(True)
    # Also test maintenance guards independently of authentication/CSRF.
    from django.test import RequestFactory
    from pages.middleware import CmsSchemaMaintenance
    from django.http import HttpResponse
    guard = CmsSchemaMaintenance(lambda r:HttpResponse('ok'))
    for path in ('/api/pages/','/api/admin/pages/1/publish/'):
        assert guard(RequestFactory().post(path)).status_code == 503
    assert guard(RequestFactory().get('/api/public/pages/')).status_code == 200
    assert guard(RequestFactory().post('/api/cms/pages/')).status_code == 200
    report['tests'].append('legacy writes blocked; CMS requests routed to service')
    connection.close()
    settings.DATABASES['default']['NAME'] = cfg['NAME'] = 'Website_BD'
    stage('PostgreSQL constraint and maintenance checks passed: '+str(len(report['tests'])))
    migrate(clone,'pages','0003')
    migrate(clone)
    stage('New schema reverse/forward migration rehearsal passed')
    if inventory(cfg['NAME']) != before:
        raise RuntimeError('Target changed during rehearsal; refusing migration')
    migrate(cfg['NAME'])
    after = inventory(cfg['NAME'])
    if any(after.get(name) != data for name,data in before.items()):
        raise RuntimeError('Legacy tables changed unexpectedly')
    report['after'] = after
    stage('Website_BD migrated; five original tables unchanged')
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT app,name FROM django_migrations ORDER BY app,name")
            report['applied_migrations'] = cur.fetchall()
    report['success'] = True
    save()
    print('Report:', outdir / 'preparation.json',flush=True)
except Exception as exc:
    report['success'] = False
    report['error_type'] = type(exc).__name__
    save()
    raise
