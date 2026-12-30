"""Assess linked content without modifying page or directory snapshots."""
from .models import MedicalCenter, MedicalDepartment


def directory_readiness(document, lock=False):
    records = []

    def collect(nodes, center_id=None, center_title='', hidden=False):
        for node in nodes:
            data = node.get('data', {})
            excluded = hidden or node.get('hidden', False)
            parent_id, parent_title = center_id, center_title
            if node['type'] == 'catalogEntry':
                parent_id, parent_title = data.get('directoryId'), data.get('title', '')
            if node['type'] in ('catalogEntry', 'catalogDetail'):
                records.append((node, center_id, center_title, excluded))
            collect(node.get('children', []), parent_id, parent_title, excluded)

    def comparable(value):
        if isinstance(value, list):
            return [comparable(item) for item in value]
        if isinstance(value, dict):
            return {key: comparable(item) for key, item in value.items() if key != 'id'}
        return value

    collect(document['blocks'])
    sources = {}
    for kind, model in [('catalogEntry', MedicalCenter), ('catalogDetail', MedicalDepartment)]:
        ids = {node['data']['directoryId'] for node, _, _, hidden in records
               if not hidden and node['type'] == kind and node.get('data', {}).get('directoryId')}
        queryset = model.objects.filter(pk__in=ids)
        if lock:
            queryset = queryset.select_for_update()
        sources[kind] = {str(obj.pk): obj for obj in queryset}

    rows = []
    for node, center_id, center_title, hidden in records:
        data, kind = node.get('data', {}), node['type']
        title = data.get('title') or 'Запись каталога'
        row = dict(id=node['id'], title=title, kind='center' if kind == 'catalogEntry' else 'department',
                   center_title=center_title, state='local', blocking=False, common_state='none',
                   message='Самостоятельное наполнение страницы. Публикуется вместе со страницей.')
        if hidden:
            row.update(state='hidden', message='Скрыто на странице. Не участвует в проверке связанных записей.')
        elif data.get('directoryId'):
            obj = sources[kind].get(data['directoryId'].lower())
            if not obj:
                row.update(state='missing', common_state='missing', code='directory_not_published', message=f'«{title}»: запись справочника не найдена. Проверьте связь или оставьте самостоятельную копию.')
            else:
                row['common_state'] = ('draft' if not obj.published_revision else
                    'new_draft' if obj.draft_revision > obj.published_revision else 'published')
                if not obj.published_revision or not obj.published_snapshot:
                    row.update(state='unpublished', code='directory_not_published', message=f'«{title}»: сначала опубликуйте запись в справочнике или оставьте самостоятельную копию.')
                elif kind == 'catalogDetail' and str(obj.center_id) != (center_id or '').lower():
                    row.update(state='wrong_parent', code='directory_parent_mismatch', message=f'«{title}»: связь с родительским центром не совпадает.')
                else:
                    local = dict(title=data.get('title'), summary=data.get('unitSummary', ''),
                        content={'schemaVersion': 2, 'blocks': [b for b in node.get('children', []) if b['type'] != 'catalogDetail']})
                    if kind == 'catalogDetail' or 'hours' in obj.published_snapshot or data.get('unitHours'):
                        local['hours'] = data.get('unitHours', '')
                    if data.get('keepPageDescription') is True:
                        local.pop('content')
                    expected = {key: obj.published_snapshot.get(key) for key in local}
                    if data.get('directoryPublishedRevision') != obj.published_revision or comparable(local) != comparable(expected):
                        row.update(state='update_required', code='directory_content_mismatch', message=f'«{title}»: сравните с опубликованным справочником и примените утверждённые сведения. Для собственного варианта оставьте самостоятельную копию.')
                    else:
                        row.update(state='ready', message='На странице утверждённые сведения справочника.')
            row['blocking'] = row['state'] != 'ready'
        rows.append(row)
    return rows


def check_directory_publication(document):
    from .cms_service import CmsError
    for row in directory_readiness(document, lock=True):
        if row['blocking']:
            raise CmsError(row['code'], row['message'], 409)
    for block in document['blocks']:
        if block['type'] == 'catalog' and block.get('data', {}).get('preset') == 'centers':
            check_center_contacts(block)
            check_center_employees(block)


def check_center_employees(catalog):
    import re
    from .cms_service import CmsError
    from .employee_directory import VISIBLE
    from .models import EmployeeRecord

    def references(node):
        if node.get('hidden'):
            return
        if node['type'] == 'employees':
            for item in node.get('data', {}).get('items', []):
                key = item.get('employeeId')
                if type(key) is int and key > 0:
                    yield key
                elif match := re.fullmatch(r'profile-([1-9][0-9]{0,9})', str(item.get('id', ''))):
                    yield int(match[1])
        for child in node.get('children', []):
            yield from references(child)

    ids = set(references(catalog))
    if not ids:
        return
    active = EmployeeRecord.objects.select_for_update().filter(
        VISIBLE, pk__in=ids, is_active=True, published__isnull=False)
    missing = ids - set(active.values_list('pk', flat=True))
    if missing:
        raise CmsError('employees_not_ready',
                       f'Сначала проверьте и опубликуйте связанные профили сотрудников. Недоступно профилей — {len(missing)}.', 409)


def check_center_contacts(catalog):
    from .cms_service import CmsError
    from .models import ContactDirectory

    def selected(node):
        if node.get('hidden'):
            return
        data = node.get('data', {})
        if node['type'] == 'contactDirectory' and data.get('contactMode') == 'selected':
            yield from data.get('selectedContactIds', [])
        for child in node.get('children', []):
            yield from selected(child)

    ids = set(selected(catalog))
    if not ids:
        return
    directory = ContactDirectory.objects.select_for_update().filter(pk=1).first()

    def contacts(block):
        return {entry['id']: entry for entry in (block or {}).get('data', {}).get('entries', []) if entry.get('id')}

    if directory:
        published = contacts(directory.published_block)
        draft = contacts(directory.draft_block)
        if all(key in published and published[key] == draft.get(key) for key in ids):
            return
    raise CmsError('contacts_not_ready', 'Сверьте выбранные контакты центров и опубликуйте их в общем справочнике.', 409)
