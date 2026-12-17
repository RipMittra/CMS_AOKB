"""R5: one effective price revision; public data never joins a service draft."""
from zoneinfo import ZoneInfo
from django.conf import settings
from django.db.models import Q
from django.utils import timezone
from nsi.services.parser import normalize_code
from .models import PriceListRevision, PriceItem

def local_today():
    return timezone.localdate(timezone=ZoneInfo('Asia/Yakutsk'))

def effective_revisions(today=None):
    today = today or local_today()
    return PriceListRevision.objects.filter(
        confirmed_at__isnull=False, valid_from__lte=today
    ).filter(Q(valid_until__isnull=True) | Q(valid_until__gte=today)).filter(
        Q(supersession__isnull=True) | Q(supersession__effective_from__gt=today)
    )

def effective_revision(today=None):
    rows = list(effective_revisions(today).select_related('document')[:2])
    # Ambiguity is a data integrity error, not a reason to choose the newest.
    if len(rows) != 1:
        return None
    row = rows[0]
    if settings.CMS_REQUIRE_CLASSIFIED_SERVICES and not (
            row.document_id and row.document_sha256 and row.confirmed_by_id
            and row.document.mime_type == 'application/pdf'):
        return None
    return row

def current_items(today=None):
    revision = effective_revision(today)
    return PriceItem.objects.filter(revision_id=revision.pk) if revision else PriceItem.objects.none()

def is_current(revision, today=None):
    current = effective_revision(today)
    return bool(current and revision.pk == current.pk)

def current_by_positions(position_ids, today=None):
    return {item.position_id: item for item in current_items(today).filter(
        position_id__in=position_ids).select_related('revision__document','nsi')}

def resolve_draft_item(link, today=None):
    old = PriceItem.objects.select_related('revision','nsi').filter(
        pk=link['item_id'], revision_id=link['revision_id']).first()
    if not old:
        return None
    if old.position_id:
        return current_items(today).filter(position_id=old.position_id).select_related('revision','nsi').first()
    return old if is_current(old.revision,today) else None

def document_url(revision):
    # The approved PDF is a media asset, not the user-entered legacy website URL.
    if revision and revision.document_sha256 and revision.document_id and revision.document.mime_type == 'application/pdf':
        url = revision.document.file.url
        if isinstance(url,str) and url.startswith('/media/') and not url.startswith('//') and '\\' not in url:
            return url
    return ''

def public_item_matches(publication, item):
    if not item or item.service_type != publication.service_type:
        return False
    if publication.service_type == 'nonmedical':
        return item.nsi_id is None
    if not (publication.service_type == 'medical' and publication.published_nsi_id
            and item.nsi_id and publication.published_code
            and normalize_code(item.code) == normalize_code(publication.published_code)
            and normalize_code(item.nsi.code) == normalize_code(publication.published_code)):
        return False
    if item.nsi_id == publication.published_nsi_id:
        return True
    frozen=publication.published_nsi
    if (item.nsi.external_id==frozen.external_id and item.nsi.name==frozen.name
            and normalize_code(item.nsi.code)==normalize_code(frozen.code)):
        return True
    from nsi.models import NsiVersionMatch
    return NsiVersionMatch.objects.filter(state__in=['exact','approved']).filter(
        Q(old_record_id=frozen.pk,new_record_id=item.nsi_id,target_version_id=item.nsi.version_id) |
        Q(old_record_id=item.nsi_id,new_record_id=frozen.pk,target_version_id=frozen.version_id)
    ).exists()

def legacy_prices_allowed(publication, revision):
    # Legacy snapshots have no frozen price identity. Never serve them after
    # switching to a managed, confirmed revision or after an ambiguous period.
    return bool(not settings.CMS_REQUIRE_CLASSIFIED_SERVICES and revision and not revision.document_sha256
                and revision.confirmed_at <= publication.published_at)

def price_view(publication, revision, items, today):
    """Return display rows and missing flag; inputs are frozen publication links."""
    if publication.price_schema_version != 2:
        validity = publication.price_validity or {}
        allowed = legacy_prices_allowed(publication,revision)
        live = {k for k,p in validity.items() if allowed and isinstance(p,dict)
                and p.get('from') == revision.valid_from.isoformat()
                and p.get('until') == (revision.valid_until.isoformat() if revision.valid_until else None)
                and p['from'] <= today.isoformat()
                and (not p.get('until') or today.isoformat() <= p['until'])}
        prices = [dict(id=b['id'],title=b['data']['title'],description=b['data']['description'])
                  for b in publication.content.get('blocks',[]) if b['type']=='text' and b['id'] in live]
        return prices, bool(set(validity)-live) or (publication.conditions in ('paid','both') and not prices), live
    if publication.conditions not in ('paid','both'):
        return [],False,set()
    result=[]; missing=False
    links=list(publication.relational_price_links.all())
    for link in links:
        item=items.get(link.position_id)
        if not public_item_matches(publication,item):
            missing=True
            continue
        labels=link.frozen_variant_labels
        description=f'{item.amount:.2f} ₽' + (f' / {item.unit}' if item.unit else '')
        description += '. ' + ('Для вариантов: '+', '.join(labels) if labels else 'Для всей услуги')
        description += f'. Прейскурант: {revision.title}.'
        result.append(dict(id='dynamic-price-'+link.pk.hex,title=item.title,description=description,
                           amount=format(item.amount,'.2f'),unit=item.unit))
    return result, missing or not links, set()

def price_context(publications, today=None):
    today=today or local_today()
    revision=effective_revision(today)
    ids={link.position_id for pub in publications if pub.price_schema_version==2
         for link in pub.relational_price_links.all()}
    items={}
    if revision and ids:
        items={i.position_id:i for i in PriceItem.objects.filter(revision=revision,position_id__in=ids).select_related('nsi')}
    return revision,items,today
