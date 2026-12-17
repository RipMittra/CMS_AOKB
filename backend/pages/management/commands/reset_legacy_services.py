"""One-off reset of the exact R7 dump, on an isolated PostgreSQL copy only."""
import hashlib
import json
import os
import re
from pathlib import Path

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import Q
from django.core.serializers.json import DjangoJSONEncoder

from pages import models as m

TARGETS = (m.ServicePublication, m.ServiceLocation, m.ServiceVariant,
           m.Service, m.PriceItem, m.PriceListRevision)
NEW_MODELS = (m.ServicePriceLink, m.ServicePublicationPriceLink,
              m.PricePosition, m.PriceRevisionSupersession, m.PriceImport, m.PriceImportRow)
PROTECTED = (m.Page, m.PagePublication, m.SiteConfiguration, m.EmployeeRecord,
             m.MedicalCenter, m.MedicalDepartment, m.ContactDirectory, m.NewsDirectory,
             m.MediaAsset, m.ServiceCategory, m.PagePlacementGrant)
OP_SCOPE = (Q(resource__startswith='/api/cms/services/') |
            Q(resource__startswith='/api/cms/price-revisions/') |
            Q(resource__startswith='/api/cms/price-workspace/'))


def manifest():
    return json.loads(Path(__file__).with_name('r7_legacy_manifest.json').read_text(encoding='utf-8'))


def encode(value):
    return json.dumps(value, cls=DjangoJSONEncoder, ensure_ascii=False,
                      sort_keys=True, separators=(',', ':'))


def snapshot(qs):
    return list(qs.order_by('pk').values())


def digest(value):
    return hashlib.sha256(encode(value).encode('utf-8')).hexdigest()


def protected_snapshot():
    result = {}
    for model in PROTECTED:
        result[model.__name__] = snapshot(model.objects.all())
    result['UnrelatedOperations'] = snapshot(m.CmsOperation.objects.exclude(OP_SCOPE))
    return result


def find_references(protected, services, publications, ids):
    # Conservative scan of persisted CMS fields, including HTML and URL strings.
    # This cannot inspect external sites, files or browser-local drafts.
    paths = sorted({row['slug'] for row in services + publications})
    route = (re.compile(r'/services/(?:' + '|'.join(map(re.escape, paths)) +
                        r')(?=/|[?#\s"\'<>]|$)', re.I) if paths else None)
    patterns = set()
    for pk in ids:
        if len(pk) == 36:
            patterns.update((pk.lower(), pk.replace('-', '').lower()))
    refs = []
    for model, records in protected.items():
        # Operation results are historical receipts, not live page references.
        if model == 'UnrelatedOperations':
            continue
        for row in records:
            text = encode(row)
            found = bool(route and route.search(text)) or any(p in text.lower() for p in patterns)
            if found:
                refs.append({'model': model, 'id': str(row['id'])})
    return refs


def build_plan(db, expected):
    target = {model.__name__: snapshot(model.objects.all()) for model in TARGETS}
    ops = snapshot(m.CmsOperation.objects.filter(OP_SCOPE))
    new_counts = {model.__name__: model.objects.count() for model in NEW_MODELS}
    if any(new_counts.values()) or any(row['service_type'] is not None or row['nsi_id'] is not None
                                    for row in target['Service'] + target['PriceItem']):
        raise CommandError('Обнаружены новые данные R1–R6. Очистка запрещена.')
    if any(row['price_schema_version'] != 1 for row in target['ServicePublication']):
        raise CommandError('Обнаружены новые публикации. Очистка запрещена.')
    actual_ids = {name: sorted(str(row['id']) for row in rows) for name, rows in target.items()}
    if not any(actual_ids.values()) and not ops:
        return {'database': db, 'already_empty': True}
    if actual_ids != expected['ids'] or sorted(str(row['id']) for row in ops) != expected['service_operation_ids']:
        raise CommandError('Идентификаторы отличаются от исходного дампа R7. Автоматическая очистка запрещена.')
    protected = protected_snapshot()
    refs = find_references(protected, target['Service'], target['ServicePublication'],
                           [pk for name, ids in actual_ids.items() if name != 'ServicePublication' for pk in ids])
    # Include membership edges in the confirmation hash; no edits to unrelated tables.
    relations = {
        'service_categories': snapshot(m.Service.categories.through.objects.all()),
        'location_variants': snapshot(m.ServiceLocation.variants.through.objects.all()),
    }
    fingerprint = digest({'database': db, 'target': target, 'operations': ops,
                          'relations': relations, 'protected': protected,
                          'source_sha256': expected['source_sha256']})
    return {'database': db, 'already_empty': False,
            'delete': {**{k:len(v) for k,v in target.items()}, 'CmsOperation (services/prices)':len(ops)},
            'preserve': {k:len(v) for k,v in protected.items()}, 'new_tables':new_counts,
            'references':refs, 'confirmation':fingerprint}


def lock_cms_tables():
    # Must run offline; table locks prevent concurrent writes while checking and deleting.
    # Include auto-created M2M tables so relationships cannot change between checks.
    tables = sorted({model._meta.db_table for model in apps.get_app_config('pages').get_models(include_auto_created=True)
                     if model._meta.managed})
    quoted = ', '.join(connection.ops.quote_name(table) for table in tables)
    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL lock_timeout = '5s'")
        cursor.execute('LOCK TABLE ' + quoted + ' IN SHARE ROW EXCLUSIVE MODE')


def apply_reset():
    """Called only inside the command's locked transaction after plan approval."""
    if not connection.in_atomic_block:
        raise CommandError('Очистка требует транзакцию.')
    before = digest(protected_snapshot())
    for model in TARGETS:
        model.objects.all().delete()
    m.CmsOperation.objects.filter(OP_SCOPE).delete()
    if any(model.objects.exists() for model in TARGETS + NEW_MODELS):
        raise CommandError('Очистка не завершена. Транзакция отменена.')
    if before != digest(protected_snapshot()):
        raise CommandError('Изменились сохраняемые записи. Транзакция отменена.')


class Command(BaseCommand):
    help = 'Plan or reset exactly the legacy service/price records from the R7 dump; isolated test database only.'

    def add_arguments(self, parser):
        parser.add_argument('--expect-db', required=True)
        parser.add_argument('--apply', metavar='CONFIRMATION')

    @transaction.atomic
    def handle(self, *args, **opts):
        if connection.vendor != 'postgresql':
            raise CommandError('Требуется PostgreSQL.')
        db = opts['expect_db']
        if not re.fullmatch(r'aokb_r7_test(?:_[a-z0-9]+)*', db):
            raise CommandError('Разрешена только отдельная БД aokb_r7_test[_suffix].')
        with connection.cursor() as cursor:
            cursor.execute('SELECT current_database()')
            actual = cursor.fetchone()[0]
        if db != actual:
            raise CommandError('Подключение не соответствует --expect-db.')
        if opts['apply'] and os.environ.get('AOKB_R7_ALLOW_RESET') != '1':
            raise CommandError('Для записи требуется AOKB_R7_ALLOW_RESET=1.')
        lock_cms_tables()
        plan = build_plan(db, manifest())
        self.stdout.write(json.dumps(plan, ensure_ascii=False, indent=2))
        if plan['already_empty'] or not opts['apply']:
            return
        if plan['references']:
            raise CommandError('Есть ссылки из сохраняемых разделов. Исправьте их вручную и повторите план.')
        if opts['apply'] != plan['confirmation']:
            raise CommandError('Контрольный хэш изменился. Получите новый план.')
        apply_reset()
        self.stdout.write(self.style.SUCCESS('Старые услуги и цены удалены; сохраняемые данные не изменились.'))
