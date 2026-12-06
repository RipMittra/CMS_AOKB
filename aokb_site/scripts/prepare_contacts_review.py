"""Create one independent contacts review draft; preserve every existing page/publication."""
import hashlib
import copy
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
backend = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(backend))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection, transaction
from pages.models import Page, PagePublication, SiteConfiguration
from pages.cms_service import write_draft, lock_site
from pages.contacts_reorganization import reorganize_contacts

cfg = settings.DATABASES['default']
if cfg['NAME'] != 'Website_BD' or str(cfg['HOST']) not in {'127.0.0.1','localhost'}:
    raise RuntimeError('Restricted to local Website_BD')
client_id = uuid.uuid5(uuid.NAMESPACE_URL,'aokb:contacts-review:2026-11-30:stage-1')
out = backend.parent/'storage'/'backups'/('contacts_review_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S'))
out.mkdir(parents=True,exist_ok=False)
report = {'success':False}
def write(name, value):
    (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
def fingerprint(model):
    return list(model.objects.order_by('pk').values())
try:
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute('SET TRANSACTION READ ONLY')
        source = Page.objects.get(parent__isnull=True,slug='contacts')
        source_id, revision = source.pk, source.draft_revision
        before = {model: fingerprint(model) for model in (Page,PagePublication,SiteConfiguration)}
        original = source.content
        reviewed, changes = reorganize_contacts(original)
        actors = list(get_user_model().objects.filter(is_active=True,groups__name='Administrator').distinct())
        if len(actors) != 1:
            raise RuntimeError('One existing CMS administrator required')
    write('source-draft.json',original)
    write('review-document.json',reviewed)
    write('conversion-details.json',changes)
    env = os.environ.copy()
    env.update(PGHOST=str(cfg['HOST']),PGPORT=str(cfg['PORT']),PGUSER=cfg['USER'],PGPASSWORD=cfg['PASSWORD'])
    pgbin = Path('C:/Program Files/PostgreSQL/17/bin')
    dump = out/'Website_BD.before.dump'
    process = subprocess.run([str(pgbin/'pg_dump.exe'),'--no-password','--format=custom','--file',str(dump),'--dbname',cfg['NAME']],env=env,capture_output=True)
    if process.returncode or not dump.is_file() or not dump.stat().st_size:
        raise RuntimeError('Backup failed')
    listing = subprocess.run([str(pgbin/'pg_restore.exe'),'--list',str(dump)],capture_output=True)
    if listing.returncode:
        raise RuntimeError('Backup archive is unreadable')
    report['backup'] = {'bytes':dump.stat().st_size,'sha256':hashlib.sha256(dump.read_bytes()).hexdigest(),'list_readable':True,'restore_rehearsal':False}
    with transaction.atomic():
        lock_site(actors[0])
        existing = Page.objects.filter(client_id=client_id).first()
        if existing:
            report.update(action='already_exists_preserved',review_id=existing.pk)
        else:
            if Page.objects.filter(parent__isnull=True,slug='contacts-review').exists():
                raise RuntimeError('Review address already occupied')
            if Page.objects.get(pk=source_id).draft_revision != revision:
                raise RuntimeError('Contacts changed; prepare again')
            result, _, _ = write_draft(actors[0],dict(operation_id=str(uuid.uuid5(client_id,'create')),client_id=str(client_id),
                title='Контакты — подготовка к обновлению',slug='contacts-review',parent=None,content=reviewed,
                seo_title='',seo_description=''))
            report.update(action='created',review_id=result['id'])
        for model, rows in before.items():
            expected = copy.deepcopy(rows)
            if model is SiteConfiguration and report['action'] == 'created':
                expected[0]['structure_version'] += 1
            current = list(model.objects.filter(pk__in=[row['id'] for row in rows]).order_by('pk').values())
            if current != expected:
                raise RuntimeError('Existing data changed; refusing commit')
        if fingerprint(PagePublication) != before[PagePublication]:
            raise RuntimeError('Publication or site configuration changed')
        if Page.objects.count() != len(before[Page]) + (report['action'] == 'created'):
            raise RuntimeError('Unexpected page count')
        if PagePublication.objects.filter(page_id=report['review_id']).exists():
            raise RuntimeError('Review draft must remain unpublished')
    report.update(success=True,source_id=source_id,source_revision=revision,existing_pages_unchanged=True,publications_unchanged=True,
        primary_contacts=changes['primary_contacts'],paid_contacts=changes['paid_contacts'],subdivision_locations=changes['subdivision_locations'])
    write('report.json',report)
    print(json.dumps({**report,'report':str(out/'report.json')},ensure_ascii=True))
except Exception as error:
    report['error_type'] = type(error).__name__
    write('report.json',report)
    print(json.dumps({'success':False,'error_type':type(error).__name__,'report':str(out/'report.json')}))
    raise SystemExit(1)
