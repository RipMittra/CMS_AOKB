"""Conservative continuity: do not infer identity from a reused code alone."""
from collections import Counter
from django.db import transaction
from django.utils import timezone
from ..models import NsiDictionary, NsiDictionaryVersion, NsiMedicalService, NsiVersionMatch
from .parser import NsiError, version_key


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


def preview(target):
    active_id = target.dictionary.active_version_id
    by_id, by_code = indexes(target)
    counts = Counter()
    changed_ids = []
    if active_id and active_id != target.pk:
        old_rows = list(NsiMedicalService.objects.filter(version_id=active_id))
        for old in old_rows:
            state, _, _ = classify(old, by_id, by_code)
            counts[state] += 1
            if state != 'exact':
                changed_ids.append(old.pk)
        counts['new'] = len(set(by_id) - {r.external_id for r in old_rows})
    elif not active_id:
        counts['new'] = len(by_id)
    from pages.models import Service, PriceItem, ServicePublication
    affected = dict(services=Service.objects.filter(nsi_id__in=changed_ids).count(),
                    prices=PriceItem.objects.filter(nsi_id__in=changed_ids).count(),
                    publications=ServicePublication.objects.filter(published_nsi_id__in=changed_ids).count())
    return dict(affected_current_version=affected, active_version_id=active_id, target_version_id=target.pk,
                counts={k: counts[k] for k in ('exact', 'review', 'missing', 'new')})


@transaction.atomic
def activate(target_id, expected_active):
    target = NsiDictionaryVersion.objects.get(pk=target_id)
    dictionary = NsiDictionary.objects.select_for_update().get(pk=target.dictionary_id)
    target = dictionary.versions.get(pk=target_id)
    if dictionary.active_version_id == target.pk:
        return target
    if dictionary.active_version_id != expected_active:
        raise NsiError('Действующая версия изменилась. Повторите сравнение.')
    if target.status != 'staged':
        raise NsiError('Активировать можно только новую проверенную выгрузку.')
    previous = dictionary.active_version
    if previous and version_key(target.version) <= version_key(previous.version):
        raise NsiError('Нельзя активировать более старую или равнозначную версию.')
    by_id, by_code = indexes(target)
    if previous:
        historical = NsiMedicalService.objects.filter(version__dictionary=dictionary, version__status='validated')
        prior = {m.old_record_id: m for m in NsiVersionMatch.objects.filter(target_version=previous)
                 .select_related('new_record')}
        batch = []
        for old in historical.iterator(chunk_size=1000):
            origin = old
            if old.version_id != previous.pk:
                link = prior.get(old.pk)
                origin = link.new_record if link and link.state in ('exact', 'approved') else None
            if origin is None:
                state, candidate, reason = classify(old, by_id, by_code)
                if state == 'exact':
                    state = 'review'
                reason = 'Не подтверждена непрерывность связи через предыдущую версию. ' + reason
            else:
                state, candidate, reason = classify(origin, by_id, by_code)
            batch.append(NsiVersionMatch(old_record=old, target_version=target,
                         new_record=candidate, state=state, reason=reason))
            if len(batch) == 1000:
                NsiVersionMatch.objects.bulk_create(batch)
                batch.clear()
        NsiVersionMatch.objects.bulk_create(batch)
    target.status = 'validated'
    target.save(update_fields=['status'])
    dictionary.active_version = target
    dictionary.save(update_fields=['active_version'])
    return target


@transaction.atomic
def review_match(match_id, action, candidate_id, reason, user):
    match = NsiVersionMatch.objects.select_related('target_version').get(pk=match_id)
    dictionary = NsiDictionary.objects.select_for_update().get(pk=match.target_version.dictionary_id)
    match = NsiVersionMatch.objects.select_for_update().get(pk=match_id)
    if dictionary.active_version_id != match.target_version_id:
        raise NsiError('Проверять можно только соответствия действующей версии.')
    if match.state not in ('review', 'missing'):
        raise NsiError('Соответствие уже проверено. Обновите список.')
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
        raise NsiError('Укажите основание решения.')
    if action == 'approve':
        candidate = NsiMedicalService.objects.filter(pk=candidate_id, version_id=match.target_version_id,
                                                     is_active=True).exclude(normalized_code='').first()
        if not candidate:
            raise NsiError('Выберите действующую запись целевой версии.')
        match.new_record = candidate
        match.state = 'approved'
    elif action == 'reject':
        match.state = 'rejected'
        match.new_record = None
    else:
        raise NsiError('Неизвестное действие.')
    match.reason, match.checked_by, match.checked_at = reason.strip(), user, timezone.now()
    match.full_clean()
    match.save()
    return match
