"""Add exactly one reviewed ECG draft through the existing CMS domain command.

Default: read-only audit. --apply: atomic insertion, never update or publish.
Run with the project's configured local database credentials.
"""
import argparse
import copy
import hashlib
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor
from rest_framework.test import APIRequestFactory, force_authenticate
from pages.cms_service import lock_site
from pages.medical_units_api import require_editor
from pages.models import Service, ServiceCategory, ServicePublication, PagePublication
from pages.services_api import ServiceCategories, write, represent
from pages.service_readiness import assess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--apply', action='store_true')
args = parser.parse_args()
cfg = settings.DATABASES['default']
if connection.vendor != 'postgresql' or cfg['NAME'] != 'Website_BD' or cfg['HOST'] not in ('127.0.0.1', 'localhost'):
    raise RuntimeError('Only the configured local Website_BD is supported.')
if MigrationExecutor(connection).migration_plan([('pages', '0011_service_publication_content')]):
    raise RuntimeError('Required migrations have not been applied; no changes made.')

manifest = json.loads((backend.parent / 'output/services/ecg-first-draft.json').read_text(encoding='utf-8'))
def ident(label):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'https://aokb28.su/cms/first-ecg/' + label))

def fingerprints():
    """Keep row hashes, not private page content or user credentials, in the report."""
    result = {}
    with connection.cursor() as cursor:
        cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
        for (table,) in cursor.fetchall():
            if not table.startswith('pages_'):
                continue
            cursor.execute('SELECT row_to_json(t)::text FROM public.' + connection.ops.quote_name(table) + ' t')
            values = [hashlib.sha256(row[0].encode()).hexdigest() for row in cursor.fetchall()]
            result[table] = sorted(values)
    return result

report = {'applied': False, 'database': cfg['NAME'], 'service_id': ident('service'),
          'captured_at': datetime.now(timezone.utc).isoformat()}
with transaction.atomic():
    if not args.apply:
        with connection.cursor() as cursor:
            cursor.execute('SET TRANSACTION READ ONLY')
    editors = get_user_model().objects.filter(is_active=True, groups__name__in=['Editor', 'Administrator']).distinct().order_by('pk')
    user = editors.first()
    if user is None:
        raise RuntimeError('No active CMS editor; no changes made.')
    require_editor(user)
    if args.apply:
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL lock_timeout='5s'")
        _, user = lock_site(user)
        require_editor(user)
        # Serialize content writes for preservation checks; fail promptly if busy.
        with connection.cursor() as cursor:
            cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename LIKE 'pages_%' ORDER BY tablename")
            for (table,) in cursor.fetchall():
                cursor.execute('LOCK TABLE public.' + connection.ops.quote_name(table) + ' IN SHARE ROW EXCLUSIVE MODE')
    report['before'] = fingerprints()
    report['existing_service_count'] = Service.objects.count()
    existing = Service.objects.filter(slug='ecg').first()
    report['ecg_exists'] = existing is not None
    report['category_exists'] = ServiceCategory.objects.filter(slug=manifest['category']['slug']).exists()
    report['active_contact_publication'] = PagePublication.objects.filter(path='/contacts/', is_active=True).exists()
    if args.apply:
        if existing:
            if str(existing.pk) != ident('service'):
                raise RuntimeError('An ECG record already exists; manual content will not be overwritten.')
            report['already_exists_no_changes'] = True
            service = existing
        else:
            if Service.objects.filter(pk=ident('service')).exists():
                raise RuntimeError('Seed identifier already belongs to another record.')
            category = ServiceCategory.objects.filter(slug=manifest['category']['slug']).first()
            if category is None:
                payload = dict(operation_id=ident('category-operation'), client_id=ident('category'), **manifest['category'])
                request = APIRequestFactory().post('/api/cms/service-categories/', payload, format='json')
                force_authenticate(request, user=user)
                response = ServiceCategories.as_view()(request)
                if response.status_code != 201:
                    raise RuntimeError('Category creation failed; transaction rolled back.')
                category = ServiceCategory.objects.get(pk=response.data['id'])
            draft = copy.deepcopy(manifest['draft'])
            draft['category_ids'] = [str(category.pk)]
            for index, row in enumerate(draft['locations']):
                row['id'] = ident('location-' + str(index))
                for source in row['sources']:
                    source['checked_at'] = manifest['source_checked_at']
            for index, row in enumerate(draft['instructions']):
                row['id'] = ident('instruction-' + str(index))
            for source in draft['sources']:
                source['checked_at'] = manifest['source_checked_at']
            result, status, _ = write(user, dict(operation_id=ident('service-operation'), client_id=ident('service'), draft=draft))
            if status != 201:
                raise RuntimeError('Unexpected creation result.')
            service = Service.objects.get(pk=result['id'])
            report['applied'] = True
        report['after'] = fingerprints()
        allowed = {'pages_service': 1, 'pages_servicecategory': int(not report['category_exists']),
                   'pages_service_categories': 1, 'pages_servicelocation': 1,
                   'pages_cmsoperation': 1 + int(not report['category_exists'])} if report['applied'] else {}
        for table, before in report['before'].items():
            after = report['after'][table]
            added = len(after) - len(before)
            if not set(before).issubset(after) or added != allowed.get(table, 0):
                raise RuntimeError('Unexpected change in ' + table + '; transaction rolled back.')
        if ServicePublication.objects.filter(service=service).exists():
            if report['applied']:
                raise RuntimeError('Unexpected publication; transaction rolled back.')
        report['existing_rows_preserved'] = True
        report['record'] = represent(service)
        readiness = assess(service)
        report['missing_before_publication'] = [row for row in readiness['checks'] if not row['ok']]
        report['publications_changed'] = False
        report['service_count_after'] = Service.objects.count()
    else:
        report['editor_available'] = True
        if existing:
            report['record'] = represent(existing)
            report['missing_before_publication'] = [row for row in assess(existing)['checks'] if not row['ok']]
            report['published'] = ServicePublication.objects.filter(service=existing, is_active=True).exists()

out = backend.parent / 'storage/imports/first-ecg'
out.mkdir(parents=True, exist_ok=True)
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
target = out / (stamp + ('-apply.json' if args.apply else '-audit.json'))
target.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
print(json.dumps({key: value for key, value in report.items() if key not in ('before', 'after', 'record')}
                 | {'report': str(target)}, ensure_ascii=True))
