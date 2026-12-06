"""Read-only baseline for the departments/contacts checkpoint. No credentials in output."""
import os, sys, json, hashlib
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.db import connection, transaction
from pages.models import Page, PagePublication, SiteConfiguration
from pages.cms_service import path_for

def links(value, location=''):
    result = []
    if isinstance(value, dict):
        for key, child in value.items():
            path = f'{location}/{key}'
            if isinstance(child, str) and (any(part in key.lower() for part in ('url', 'href')) or child.startswith(('/', 'https://', 'http://'))):
                result.append({'field': path, 'value': child if not child.startswith('data:') else '[embedded media sha256:' + hashlib.sha256(child.encode()).hexdigest() + ']'})
            result.extend(links(child, path))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            result.extend(links(child, f'{location}/{i}'))
    return result

with transaction.atomic():
    with connection.cursor() as cursor:
        cursor.execute('SET TRANSACTION READ ONLY')
        cursor.execute('SELECT app,name FROM django_migrations ORDER BY app,name')
        migrations = cursor.fetchall()
    pages = list(Page.objects.order_by('id').values('id','title','slug','parent_id','draft_revision','content','is_published'))
    page_models = {p.pk:p for p in Page.objects.select_related('parent')}
    for page in pages:
        content = page.pop('content')
        page['draft_path'] = path_for(page_models[page['id']])
        page['schema_version'] = content.get('schemaVersion') if isinstance(content, dict) else None
        page['links'] = links(content)
    publications = list(PagePublication.objects.order_by('page_id').values('page_id','title','path','is_active','source_revision','publication_version','content'))
    for publication in publications:
        content = publication.pop('content')
        publication['schema_version'] = content.get('schemaVersion')
        publication['links'] = links(content)
    report = {'captured_at':datetime.now(timezone.utc).isoformat(),'pages':pages,'publications':publications,
              'configuration':list(SiteConfiguration.objects.values()),'migrations':migrations}
out = Path(__file__).resolve().parents[2] / 'отчёты' / 'SECTIONS_BASELINE_2026-11-24.json'
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'pages':[{k:v for k,v in p.items() if k != 'links'} for p in pages],
                  'publications':[{k:v for k,v in p.items() if k != 'links'} for p in publications],
                  'configuration':report['configuration']}, ensure_ascii=True, indent=2))
