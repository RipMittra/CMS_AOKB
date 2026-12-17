"""Read-only, aggregate audit before/after service migration."""
import json
from collections import Counter
from uuid import UUID

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F

from pages.models import PriceItem, PriceListRevision, Service, ServicePublication


def uuid_key(value):
    try:
        return str(UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        return None


class Command(BaseCommand):
    help = 'Read-only inventory of legacy services, prices and price links (no names or credentials).'

    @transaction.atomic
    def handle(self, *args, **options):
        # A PostgreSQL read-only repeatable snapshot keeps counts consistent and
        # makes accidental writes fail. Run as a standalone management command.
        from django.db import connection
        if connection.vendor == 'postgresql':
            with connection.cursor() as cursor:
                cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        price_by_id = {str(pk): str(revision) for pk, revision in
                       PriceItem.objects.values_list('pk', 'revision_id')}
        counts = Counter()
        for service in Service.objects.only('id', 'price_links').iterator():
            links = service.price_links
            if not isinstance(links, list):
                counts['malformed_price_links'] += 1
                continue
            for link in links:
                counts['legacy_links'] += 1
                if not isinstance(link, dict):
                    counts['malformed_links'] += 1
                    continue
                item = uuid_key(link.get('item_id'))
                revision = uuid_key(link.get('revision_id'))
                if item is None or revision is None:
                    counts['malformed_or_new_links'] += 1
                elif item not in price_by_id:
                    counts['dangling_item'] += 1
                elif price_by_id[item] != revision:
                    counts['revision_mismatch'] += 1
        report = {
            'services': Service.objects.count(),
            'price_revisions': PriceListRevision.objects.count(),
            'confirmed_revisions': PriceListRevision.objects.filter(confirmed_at__isnull=False).count(),
            'price_items': len(price_by_id),
            'publications': ServicePublication.objects.count(),
            'active_publications': ServicePublication.objects.filter(is_active=True).count(),
            'active_publications_with_changed_drafts': ServicePublication.objects.filter(
                is_active=True).exclude(source_revision=F('service__draft_revision')).count(),
            'links': dict(counts),
        }
        self.stdout.write(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
