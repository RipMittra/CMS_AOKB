"""One shared employee record; public views read only its publication."""
import copy
import hashlib
import json
import re
from datetime import date
from datetime import timedelta
from django.db import transaction, DatabaseError
from django.db.models import Q, F
from django.utils import timezone
from rest_framework.response import Response
from .cms_api import CmsAPIView
from .cms_service import CmsError, roles, lock_site, uuid_value
from .medical_units_api import require_editor
from .models import EmployeeRecord, CmsOperation, MedicalCenter, MedicalDepartment
from .section_fields import validate_section_fields

FIELDS = {'name', 'position', 'department', 'imageUrl', 'description', 'biographyHtml', 'sourceUrl', 'experience', 'education', 'accreditation', 'qualification'}
VISIBLE = Q(draft__deleted__isnull=True) | Q(draft__deleted=False)


def profile_card(document):
    # Used only when transferring legacy profile documents.
    for block in document.get('blocks', []):
        if block.get('type') != 'employees' or block.get('hidden') or block.get('data', {}).get('displayMode') == 'directory':
            continue
        items = block.get('data', {}).get('items', [])
        if len(items) == 1 and items[0].get('name', '').strip():
            return items[0]


def profile_document(data):
    fields = copy.deepcopy(data.get('fields', {}))
    fields['id'] = 'employee-fields'
    fields['linkUrl'] = ''
    return {'schemaVersion': 2, 'blocks': [
        {'id': 'employee-name', 'type': 'heading', 'data': {'text': fields.get('name', ''), 'level': 'h1'}, 'style': {}, 'responsive': {}},
        {'id': 'employee-data', 'type': 'employees', 'data': {'displayMode': 'profile', 'items': [fields]}, 'style': {}, 'responsive': {}},
        *copy.deepcopy(data.get('extraBlocks', [])),
    ]}


def employee_units():
    return {str(pk): snapshot['title'] for model in (MedicalCenter, MedicalDepartment)
            for pk, snapshot in model.objects.filter(published_revision__gt=0).values_list('pk', 'published_snapshot')
            if snapshot.get('title')}


def employee_draft(payload, previous):
    fields = validate_fields(payload['fields'])
    old = previous.get('fields', {})
    ids = payload.get('unitIds', previous.get('unitIds', []))
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids) or len(set(ids)) != len(ids):
        raise CmsError('validation_error', 'Проверьте выбранные подразделения.')
    if ids:
        units = employee_units()
        if any(i not in units for i in ids) or fields.get('department') != '; '.join(units[i] for i in ids):
            raise CmsError('validation_error', 'Названия подразделений изменились. Выберите их заново.')
    for key in ('department', 'education', 'accreditation', 'qualification'):
        value = fields.get(key, '')
        if value == old.get(key, ''):
            continue
        if key == 'department' and re.search(r'\bобразование\b|свидетельство об аккредитации', value, re.I):
            raise CmsError('validation_error', 'Перенесите сведения об образовании или аккредитации в соответствующее поле.')
        if key in ('education', 'accreditation') and re.search(r'квалификационная категория', value, re.I):
            raise CmsError('validation_error', 'Укажите категорию в поле квалификационной категории.')
        if key in ('education', 'qualification') and re.search(r'свидетельство об аккредитации', value, re.I):
            raise CmsError('validation_error', 'Перенесите свидетельство в поле аккредитации.')
        if key in ('qualification', 'accreditation'):
            for day, month, year in re.findall(r'(?<!\d)(\d{1,2})\.(\d{1,2})\.(\d{4})(?!\d)', value):
                try:
                    date(int(year), int(month), int(day))
                except ValueError:
                    raise CmsError('validation_error', 'Проверьте дату аккредитации или категории.')
    result = {**previous, 'fields': fields}
    if ids or 'unitIds' in previous:
        result['unitIds'] = ids
    return result


def represent(obj):
    return {'id': obj.pk, 'fields': obj.draft.get('fields', {}),
            'unitIds': obj.draft.get('unitIds', []),
            'draft': {'content': profile_document(obj.draft)}, 'draft_revision': obj.draft_revision,
            'publication': {'version': obj.publication_version, 'is_active': obj.is_active,
                            'path': '/employee/?id=' + str(obj.pk)},
            'status': {'has_unpublished_changes': obj.draft_revision != obj.source_revision}}


def public_card(obj, data):
    fields = data.get('fields', {})
    return {**{key: fields.get(key, '') for key in ('name', 'position', 'department', 'imageUrl')},
            'id': f'profile-{obj.pk}', 'employeeId': obj.pk, 'linkUrl': '/employee/?id=' + str(obj.pk)}


def get_employee(pk, lock=False):
    query = EmployeeRecord.objects.select_for_update() if lock else EmployeeRecord.objects
    obj = query.filter(VISIBLE, pk=pk).first()
    if obj is None:
        raise CmsError('employee_not_found', 'Сотрудник не найден.', 404)
    return obj


def directory(request, management=False):
    q = request.query_params.get('q', '')
    department = request.query_params.get('department', '')
    offset = request.query_params.get('offset', '0')
    if len(q) > 200 or len(department) > 500 or not offset.isascii() or not offset.isdecimal() or len(offset) > 5:
        raise CmsError('validation_error', 'Некорректный запрос списка сотрудников.')
    query = EmployeeRecord.objects.filter(VISIBLE) if management else EmployeeRecord.objects.filter(VISIBLE, is_active=True, published__isnull=False)
    items, departments = [], set()
    for obj in query.iterator(chunk_size=100):
        data = obj.draft if management else obj.published
        fields = data.get('fields', {})
        unit = fields.get('department', '')
        titles = unit.split('; ') if data.get('unitIds') else [unit]
        departments.update(filter(None, titles))
        if department and department not in titles:
            continue
        if q.strip().casefold() not in ' '.join(fields.get(key, '') for key in ('name', 'position', 'department')).casefold():
            continue
        item = public_card(obj, data)
        if management:
            item['state'] = ('Черновик' if obj.published is None else 'Снят с сайта' if not obj.is_active else
                             'На сайте · есть правки' if obj.draft_revision != obj.source_revision else 'На сайте')
            item['is_active'] = obj.is_active
        items.append(item)
    items.sort(key=lambda item: (item['name'].casefold(), item['employeeId']))
    start = int(offset)
    page_size = 20 if management else 50
    return {**({'units': employee_units()} if management else {}),
            'items': items[start:start + page_size], 'total': len(items), 'offset': start, 'departments': sorted(departments),
            'next_offset': start + page_size if len(items) > start + page_size else None}


def publication_summary():
    rows = EmployeeRecord.objects.filter(VISIBLE)
    total = rows.count()
    pending = rows.filter(Q(published__isnull=True) | Q(is_active=False) | ~Q(draft_revision=F('source_revision'))).count()
    return {'total': total, 'pending': pending}


class EmployeeBulkPublish(CmsAPIView):
    def get(self, request):
        require_editor(request.user)
        return Response(publication_summary())

    @transaction.atomic
    def post(self, request):
        require_editor(request.user)
        payload = request.data
        if not isinstance(payload, dict) or set(payload) != {'operation_id', 'expected_pending'}:
            raise CmsError('validation_error', 'Некорректные параметры публикации.')
        operation = uuid_value(payload['operation_id'], 'operation_id')
        if type(payload['expected_pending']) is not int or payload['expected_pending'] < 0:
            raise CmsError('validation_error', 'Некорректное количество профилей.')
        lock_site(request.user)
        key = dict(user=request.user, method='POST', resource='/api/cms/employees/bulk-publish/', operation_id=operation)
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        prior = CmsOperation.objects.filter(**key).first()
        if prior:
            if prior.payload_hash != digest:
                raise CmsError('operation_payload_mismatch', 'Идентификатор операции уже использован.', 409)
            return Response(prior.result)
        pending = list(EmployeeRecord.objects.select_for_update().filter(VISIBLE).filter(
            Q(published__isnull=True) | Q(is_active=False) | ~Q(draft_revision=F('source_revision'))))
        if len(pending) != payload['expected_pending']:
            raise CmsError('publication_conflict', 'Список изменился. Обновите количество перед публикацией.', 409)
        for obj in pending:
            validate_fields(obj.draft.get('fields', {}))
        for obj in pending:
            obj.published = copy.deepcopy(obj.draft)
            obj.source_revision = obj.draft_revision
            obj.publication_version += 1
            obj.is_active = True
        EmployeeRecord.objects.bulk_update(pending, ['published', 'source_revision', 'publication_version', 'is_active'], batch_size=100)
        result = {'published': len(pending), 'total': EmployeeRecord.objects.filter(VISIBLE).count()}
        now = timezone.now()
        CmsOperation.objects.create(**key, payload_hash=digest, status='completed', result=result,
                                   response_status=200, completed_at=now, expires_at=now + timedelta(days=7))
        return Response(result)


class EmployeeDirectory(CmsAPIView):
    def get(self, request):
        roles(request.user)
        management = request.query_params.get('management') == 'true'
        if management:
            require_editor(request.user)
        return Response(directory(request, management))


class PublicEmployeeDirectory(CmsAPIView):
    authentication_classes = []
    def get(self, request):
        return Response(directory(request))


class EmployeeDraftReferences(CmsAPIView):
    preview = True
    def get(self, request):
        if self.preview:
            require_editor(request.user)
        raw = request.query_params.get('ids', '')
        ids = raw.split(',') if raw else []
        if len(ids) > 1000 or any(not value.isascii() or not value.isdecimal() or len(value) > 10 or int(value) < 1 for value in ids):
            raise CmsError('validation_error', 'Некорректный список сотрудников.')
        filters = {} if self.preview else {'is_active': True, 'published__isnull': False}
        rows = EmployeeRecord.objects.filter(VISIBLE, pk__in=[int(value) for value in ids], **filters)
        if self.preview:
            response = Response({'items': [public_card(obj, obj.draft) for obj in rows]})
            response['Cache-Control'] = 'private, no-store'
            return response
        return Response({'items': [public_card(obj, obj.published) for obj in rows.iterator(chunk_size=100)]})


class PublicEmployeeReferences(EmployeeDraftReferences):
    authentication_classes = []
    preview = False


class PublicEmployee(CmsAPIView):
    authentication_classes = []
    def get(self, request, pk=None):
        if pk is None:
            slug = request.query_params.get('slug', '')
            obj = EmployeeRecord.objects.filter(VISIBLE, source_page__slug=slug, is_active=True, published__isnull=False).first()
        else:
            obj = EmployeeRecord.objects.filter(VISIBLE, pk=pk, is_active=True, published__isnull=False).first()
        if obj is None:
            raise CmsError('employee_not_found', 'Профиль не опубликован или снят с сайта.', 404)
        return Response({'id': obj.pk, 'name': obj.published.get('fields', {}).get('name', ''),
                         'content': profile_document(obj.published), 'path': '/employee/?id=' + str(obj.pk)})


def validate_fields(fields):
    if not isinstance(fields, dict) or set(fields) - FIELDS or not isinstance(fields.get('name'), str) or not fields['name'].strip():
        raise CmsError('validation_error', 'Заполните имя сотрудника и проверьте поля.')
    try:
        validate_section_fields('employees', {'displayMode': 'profile', 'items': [fields]})
    except (ValueError, TypeError):
        raise CmsError('validation_error', 'Некорректные сведения о сотруднике.')
    return {key: value.strip() for key, value in fields.items()}


@transaction.atomic
def mutate(user, payload, action, pk=None):
    require_editor(user)
    if not isinstance(payload, dict):
        raise CmsError('validation_error', 'Ожидается JSON-объект.')
    required = {'operation_id'} | ({'client_id', 'fields'} if action == 'create' else
               {'expected_revision', 'fields'} if action == 'save' else
               {'expected_revision', 'expected_publication_version'} if action in ('publish', 'delete') else {'expected_publication_version'})
    if action in ('create', 'save') and 'unitIds' in payload:
        required.add('unitIds')
    if set(payload) != required:
        raise CmsError('validation_error', 'Некорректные параметры операции.')
    operation = uuid_value(payload['operation_id'], 'operation_id')
    lock_site(user)
    resource = '/api/cms/employees/' + (str(pk) + '/' if pk else '') + action
    key = dict(user=user, method='POST', resource=resource, operation_id=operation)
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    prior = CmsOperation.objects.filter(**key).first()
    if prior:
        if prior.payload_hash != digest:
            raise CmsError('operation_payload_mismatch', 'Идентификатор операции уже использован.', 409)
        return prior.result
    if action == 'create':
        client = uuid_value(payload['client_id'], 'client_id')
        if EmployeeRecord.objects.filter(client_id=client).exists():
            raise CmsError('employee_exists', 'Запись уже создана. Обновите список.', 409)
        obj = EmployeeRecord.objects.create(client_id=client, draft=employee_draft(payload, {'extraBlocks': []}))
    else:
        obj = get_employee(pk, lock=True)
        if 'expected_revision' in payload and (type(payload['expected_revision']) is not int or payload['expected_revision'] != obj.draft_revision):
            raise CmsError('revision_conflict', 'Запись изменена. Откройте её заново.', 409)
        if 'expected_publication_version' in payload and (type(payload['expected_publication_version']) is not int or payload['expected_publication_version'] != obj.publication_version):
            raise CmsError('publication_version_conflict', 'Публикация изменена. Откройте запись заново.', 409)
        if action == 'save':
            draft = employee_draft(payload, obj.draft)
            if draft != obj.draft:
                obj.draft = draft
                obj.draft_revision += 1
        elif action == 'publish':
            validate_fields(obj.draft.get('fields', {}))
            obj.published = copy.deepcopy(obj.draft)
            obj.source_revision = obj.draft_revision
            obj.publication_version += 1
            obj.is_active = True
        elif action == 'delete':
            obj.draft = {**obj.draft, 'deleted': True}
            obj.draft_revision += 1
            obj.is_active = False
            obj.publication_version += 1
        else:
            obj.is_active = False
            obj.publication_version += 1
        obj.save()
    result = represent(obj)
    now = timezone.now()
    CmsOperation.objects.create(**key, payload_hash=digest, status='completed', result=result,
                               response_status=200, completed_at=now, expires_at=now + timedelta(days=7))
    return result


class EmployeeRecords(CmsAPIView):
    def post(self, request):
        require_editor(request.user)
        return Response(mutate(request.user, request.data, 'create'), status=201)


class EmployeeDetail(CmsAPIView):
    def get(self, request, pk):
        require_editor(request.user)
        return Response(represent(get_employee(pk)))
    def patch(self, request, pk):
        require_editor(request.user)
        return Response(mutate(request.user, request.data, 'save', pk))


class EmployeePublish(CmsAPIView):
    action = 'publish'
    def post(self, request, pk):
        require_editor(request.user)
        return Response(mutate(request.user, request.data, self.action, pk))


class EmployeeUnpublish(EmployeePublish):
    action = 'unpublish'


class EmployeeDelete(EmployeePublish):
    action = 'delete'
