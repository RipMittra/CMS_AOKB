"""Import complete, independently selectable versions."""
from django.core.files.base import ContentFile
from django.db import transaction
from ..models import NsiDictionary, NsiDictionaryVersion, NsiMedicalService
from .parser import NAME, OID, NsiError, parse_source


def stage(data, filename, oid, version, user=None):
    parsed = parse_source(data, filename, oid, version)
    stored = None
    try:
        with transaction.atomic():
            dictionary, _ = NsiDictionary.objects.get_or_create(oid=OID, defaults={'name': NAME})
            dictionary = NsiDictionary.objects.select_for_update().get(pk=dictionary.pk)
            existing = dictionary.versions.filter(version=version).first()
            if existing:
                if existing.status == 'rejected':
                    raise NsiError('Эта редакция отклонена и недоступна для выбора.')
                if existing.checksum != parsed.checksum:
                    raise NsiError('Такая версия уже импортирована с другим содержимым.')
                return existing, parsed.stats, False
            v = NsiDictionaryVersion(dictionary=dictionary, version=version, checksum=parsed.checksum,
                                     imported_by=user, status='imported')
            suffix = '.zip' if filename.lower().endswith('.zip') else '.csv'
            v.source_file.save(f'{oid}_{version}{suffix}', ContentFile(data), save=False)
            stored = (v.source_file.storage, v.source_file.name)
            v.save()
            NsiMedicalService.objects.bulk_create(
                [NsiMedicalService(version=v, **row) for row in parsed.rows], batch_size=1000)
            return v, parsed.stats, True
    except Exception:
        if stored:
            stored[0].delete(stored[1])
        raise
