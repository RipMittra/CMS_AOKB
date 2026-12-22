"""One-time publication of the current service list and its existing page block."""

import copy
import uuid

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from pages.cms_service import change_publication
from pages.models import Page, PagePublication, PaidServiceList


with transaction.atomic():
    row = PaidServiceList.objects.select_for_update().get(pk=1)
    source = row.draft.get('items', [])
    if not source or len(source) != 1438:
        raise RuntimeError(f'Unexpected service list size: {len(source)}')
    items = []
    for item in source:
        title = str(item.get('title', '')).strip()
        if not title:
            raise RuntimeError('Service without title')
        parts = [part.strip() for part in str(item.get('group', '')).split('/') if part.strip()]
        flags = set(item.get('flags', []))
        items.append({
            'id': item['id'], 'code': item.get('code', ''), 'title': title,
            'group': parts[0] if parts else 'Другие услуги',
            'category': ' / '.join(parts[1:]) if len(parts) > 1 else 'Без категории',
            'price': item.get('amount') if item.get('nsi_id') and flags <= {'source_recognition_review'} else None,
        })
    row.catalog_published = {
        'items': items, 'published_at': timezone.now().isoformat(),
        'source_revision': row.revision,
    }
    row.save(update_fields=['catalog_published'])

    page = Page.objects.select_for_update().get(slug='services', parent=None)
    document = copy.deepcopy(page.content)
    blocks = [block for block in document.get('blocks', []) if block.get('type') == 'serviceCatalog']
    if len(blocks) != 1:
        raise RuntimeError(f'Expected one service catalog block, found {len(blocks)}')
    blocks[0].setdefault('data', {})['source'] = 'published_service_list'
    if document != page.content:
        page.content = document
        page.draft_revision += 1
        page.save(update_fields=['content', 'draft_revision'])

    actor = get_user_model().objects.filter(groups__name='Administrator', is_active=True).first()
    if actor is None:
        raise RuntimeError('No active administrator account')
    publication = PagePublication.objects.filter(page=page).first()
    result, _ = change_publication(actor, page.pk, {
        'operation_id': str(uuid.uuid4()),
        'expected_revision': page.draft_revision,
        'expected_publication_version': publication.publication_version if publication else 0,
    })
    print(f"Published {len(items)} services; prices: {sum(item['price'] is not None for item in items)}; page: {result['publication']['path']}")
