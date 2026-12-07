"""Read-only, content-only export. Never exports accounts, sessions or operations."""
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.core import serializers
from django.db import connection, transaction
from pages.models import (Page, MedicalCenter, MedicalDepartment, ServiceCategory,
                          Service, ServiceVariant, ServiceLocation)

out = backend.parent / 'docker' / 'demo'
out.mkdir(parents=True, exist_ok=True)
if (out / 'source-content.json').exists():
    raise SystemExit('Existing source snapshot preserved. Use a new reviewed version to replace it.')
with transaction.atomic():
    with connection.cursor() as cursor:
        cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
    pages = list(Page.objects.filter(slug__in=[
        'home', 'about', 'centers', 'contacts', 'contacts-review', 'services', 'services-review'
    ], parent__isnull=True).order_by('pk'))
    categories = list(ServiceCategory.objects.order_by('order', 'title'))
    # Two examples per category; preserve the multi-category consultation example.
    ids = set()
    for category in categories:
        ids.update(Service.objects.filter(categories=category).exclude(slug='02122026')
                   .order_by('title').values_list('pk', flat=True)[:2])
    ids.update(Service.objects.filter(slug__in=['ecg', 'holter', 'coloproctologist-consultation'])
               .values_list('pk', flat=True))
    models = [list(MedicalCenter.objects.order_by('pk')),
              list(MedicalDepartment.objects.order_by('pk')), pages, categories,
              list(Service.objects.filter(pk__in=ids).order_by('slug')),
              list(ServiceVariant.objects.filter(service_id__in=ids).order_by('pk')),
              list(ServiceLocation.objects.filter(service_id__in=ids).order_by('pk'))]
    rows = json.loads(serializers.serialize('json', [item for group in models for item in group]))
    for row in rows:
        fields = row['fields']
        if row['model'] == 'pages.page':
            fields.update(created_by=None, is_published=False, published_content={}, draft_revision=1)
        if row['model'] in ('pages.medicalcenter', 'pages.medicaldepartment'):
            fields.update(published_snapshot={}, published_revision=0, published_at=None, draft_revision=1)
        if row['model'] == 'pages.service':
            fields['draft_revision'] = 1
            # Price data is not part of this demo. Avoid dangling PriceItem references.
            fields['price_links'] = []
            fields['review_note'] = ('Демонстрационный черновик. Цены не перенесены. ' + fields.get('review_note', ''))[:1000]
    payload = {'captured_at': datetime.now(timezone.utc).isoformat(), 'records': rows,
               'publication_policy': 'drafts-only', 'accounts_included': False}
(out / 'source-content.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'pages':len(pages), 'categories':len(categories), 'services':len(ids),
                  'records':len(rows), 'output':'docker/demo/source-content.json'}))
