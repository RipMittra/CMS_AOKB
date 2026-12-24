"""Conservative continuity: do not infer identity from a reused code alone."""
from collections import Counter
from ..models import NsiMedicalService


def signature(row):
    return row.normalized_code, row.name, row.is_active, row.date_out


def classify(old, by_id, by_code):
    candidate = by_id.get(old.external_id)
    if candidate is not None:
        if signature(old) == signature(candidate):
            return 'exact', candidate, 'Совпадают ID, код, название и актуальность.'
        return 'review', candidate, 'Изменились сведения записи.'
    candidate = by_code.get(old.normalized_code) if old.normalized_code else None
    if candidate:
        return 'review', candidate, 'Код найден у другого ID; требуется проверка.'
    return 'missing', None, 'Запись отсутствует.'


def indexes(target):
    rows = list(target.medical_services.all())
    return ({r.external_id: r for r in rows},
            {r.normalized_code: r for r in rows if r.is_active and r.normalized_code})


def preview(source, target):
    source_id = source.pk
    by_id, by_code = indexes(target)
    counts = Counter()
    changed_ids = []
    if source_id and source_id != target.pk:
        old_rows = list(NsiMedicalService.objects.filter(version_id=source_id))
        for old in old_rows:
            state, _, _ = classify(old, by_id, by_code)
            counts[state] += 1
            if state != 'exact':
                changed_ids.append(old.pk)
        counts['new'] = len(set(by_id) - {r.external_id for r in old_rows})
    elif not source_id:
        counts['new'] = len(by_id)
    from pages.models import Service, PriceItem, ServicePublication
    affected = dict(services=Service.objects.filter(nsi_id__in=changed_ids).count(),
                    prices=PriceItem.objects.filter(nsi_id__in=changed_ids).count(),
                    publications=ServicePublication.objects.filter(published_nsi_id__in=changed_ids).count())
    return dict(affected_source_version=affected, source_version_id=source_id, target_version_id=target.pk,
                counts={k: counts[k] for k in ('exact', 'review', 'missing', 'new')})


