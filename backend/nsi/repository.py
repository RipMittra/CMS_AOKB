from django.db.models import Q
from .models import NsiDictionary, NsiMedicalService, NsiVersionMatch
from .services.parser import OID, normalize_code


def active_dictionary():
    return NsiDictionary.objects.select_related('active_version').filter(oid=OID).first()


_UNSET = object()


def search(q='', status='selectable', dictionary=_UNSET):
    if dictionary is _UNSET:
        dictionary = active_dictionary()
    if not dictionary or not dictionary.active_version_id:
        return NsiMedicalService.objects.none()
    rows = NsiMedicalService.objects.filter(version_id=dictionary.active_version_id)
    if status == 'selectable':
        rows = rows.filter(is_active=True).exclude(normalized_code='')
    elif status == 'inactive':
        rows = rows.filter(Q(is_active=False) | Q(normalized_code=''))
    if q:
        clause = Q(name__icontains=q) | Q(normalized_code__contains=normalize_code(q))
        if q.isascii() and q.isdecimal() and len(q) <= 19 and int(q) <= 9223372036854775807:
            clause |= Q(external_id=int(q))
        rows = rows.filter(clause)
    return rows.order_by('normalized_code', 'external_id', 'pk')


def resolve_current(record):
    dictionary = active_dictionary()
    if not dictionary or not dictionary.active_version_id:
        return None
    if record.version_id == dictionary.active_version_id:
        candidate = record
    else:
        match = NsiVersionMatch.objects.filter(old_record=record, target_version_id=dictionary.active_version_id,
                                               state__in=['exact', 'approved']).select_related('new_record').first()
        candidate = match.new_record if match else None
    return candidate if candidate and candidate.is_active and candidate.normalized_code else None


def represent(row):
    return dict(id=row.pk, external_id=row.external_id, code=row.code,
                normalized_code=row.normalized_code, name=row.name, is_active=row.is_active,
                selectable=bool(row.is_active and row.normalized_code), date_out=row.date_out,
                version_id=row.version_id)
