from django.db.models import Q
from .models import NsiDictionary, NsiDictionaryVersion, NsiMedicalService
from .services.parser import OID, normalize_code, NsiError


def dictionary():
    return NsiDictionary.objects.filter(oid=OID).first()


def available():
    return NsiDictionaryVersion.objects.filter(dictionary__oid=OID).exclude(status='rejected')


def selected_version(value):
    versions = available()
    if value in (None, ''):
        candidates = list(versions[:2])
        if len(candidates) == 1:
            return candidates[0]
        if not candidates:
            return None
        raise NsiError('Выберите редакцию НСИ.')
    if not str(value).isascii() or not str(value).isdecimal() or len(str(value)) > 18:
        raise NsiError('Некорректная редакция НСИ.')
    version = versions.filter(pk=int(value)).first()
    if not version:
        raise NsiError('Редакция НСИ недоступна.')
    return version


def search(q='', status='selectable', version=None):
    if not version:
        return NsiMedicalService.objects.none()
    rows = version.medical_services.all()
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


def resolve_record(record):
    if (record and record.is_active and record.normalized_code and
            record.version.status != 'rejected' and record.version.dictionary.oid == OID):
        return record
    return None


def represent(row):
    return dict(id=row.pk, external_id=row.external_id, code=row.code,
                normalized_code=row.normalized_code, name=row.name, is_active=row.is_active,
                selectable=bool(row.is_active and row.normalized_code), date_out=row.date_out,
                version_id=row.version_id)
