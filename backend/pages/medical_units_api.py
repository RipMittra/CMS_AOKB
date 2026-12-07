"""Authenticated shared drafts. Public pages keep their own immutable snapshots."""
import copy
import hashlib
import json
from datetime import timedelta
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.response import Response
from .cms_api import CmsAPIView
from .cms_service import CmsError, broad, lock_site, uuid_value
from .models import MedicalCenter, MedicalDepartment, CmsOperation


def require_editor(user):
    if not broad(user):
        raise CmsError('permission_denied','Общий справочник доступен редактору и администратору.',403)


def represent_unit(obj):
    result = dict(id=str(obj.pk),kind='center' if isinstance(obj,MedicalCenter) else 'department',
        title=obj.title,slug=obj.slug,summary=obj.summary,content=obj.content,
        draft_revision=obj.draft_revision,published_revision=obj.published_revision,
        published_at=obj.published_at.isoformat() if obj.published_at else None,
        source_url=obj.source_url,source_checked_at=obj.source_checked_at.isoformat() if obj.source_checked_at else None,
        source_note=obj.source_note)
    if isinstance(obj,MedicalDepartment):
        result.update(center_id=str(obj.center_id),hours=obj.hours)
    return result


def find_unit(model, pk, lock=False):
    qs = model.objects.select_for_update() if lock else model.objects
    obj = qs.filter(pk=pk).first()
    if obj is None:
        raise CmsError('unit_not_found','Запись справочника не найдена.',404)
    return obj


@transaction.atomic
def update_unit(user, model, pk, payload):
    require_editor(user)
    if not isinstance(payload,dict) or set(payload) != {'operation_id','expected_revision','changes'}:
        raise CmsError('validation_error','Нужны operation_id, expected_revision и changes.')
    operation_id = uuid_value(payload['operation_id'],'operation_id')
    revision = payload['expected_revision']
    if type(revision) is not int or revision < 1:
        raise CmsError('validation_error','Некорректная ревизия.')
    changes = payload['changes']
    permitted = {'title','summary','content'} | ({'hours'} if model is MedicalDepartment else set())
    if not isinstance(changes,dict) or not changes or set(changes)-permitted:
        raise CmsError('validation_error','Недопустимые поля записи.')
    if any(key in changes and (not isinstance(changes[key],str) or len(changes[key]) > maximum)
           for key,maximum in [('title',300),('summary',1000),('hours',500)]):
        raise CmsError('validation_error','Некорректные текстовые поля.')
    if 'title' in changes and not changes['title'].strip():
        raise CmsError('validation_error','Название не должно быть пустым.')
    if 'content' in changes and (not isinstance(changes['content'],dict) or type(changes['content'].get('schemaVersion')) is not int or changes['content']['schemaVersion'] != 2):
        raise CmsError('validation_error','Ожидается документ версии 2.')
    digest = hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    _, user = lock_site(user)
    require_editor(user)  # Recheck the role after obtaining the account lock.
    obj = find_unit(model,pk,lock=True)
    resource = '/api/cms/medical-' + ('centers/' if model is MedicalCenter else 'departments/') + str(obj.pk) + '/'
    key = dict(user=user,method='PATCH',resource=resource,operation_id=operation_id)
    old = CmsOperation.objects.filter(**key).first()
    if old and old.status == 'completed' and old.expires_at <= timezone.now():
        old.delete()
        old = None
    if old:
        if old.payload_hash != digest:
            raise CmsError('operation_payload_mismatch','Операция уже использована с другими данными.',409)
        if old.status != 'completed':
            raise CmsError('operation_in_progress','Операция ещё выполняется.',409)
        return copy.deepcopy(old.result), True
    if obj.draft_revision != revision:
        raise CmsError('revision_conflict','Запись изменена другим сотрудником. Сначала получите актуальную версию.',409,
                       {'current_revision':obj.draft_revision})
    changed = any(getattr(obj,key) != value for key,value in changes.items())
    for field,value in changes.items():
        setattr(obj,field,value)
    if changed:
        obj.draft_revision += 1
    try:
        obj.save()
    except (ValidationError,ValueError,TypeError,RecursionError) as error:
        raise CmsError('validation_error','Некорректное содержимое записи.') from error
    result = represent_unit(obj)
    now = timezone.now()
    CmsOperation.objects.create(**key,payload_hash=digest,status='completed',result=result,
        response_status=200,completed_at=now,expires_at=now+timedelta(days=30))
    return result, False


class MedicalCenters(CmsAPIView):
    def get(self,request):
        require_editor(request.user)
        query = request.query_params.get('q','')
        if not isinstance(query,str) or len(query)>200:
            raise CmsError('validation_error','Слишком длинный поисковый запрос.')
        rows = MedicalCenter.objects.filter(title__icontains=query).order_by('title','id')
        return Response({'items':list(rows.values('id','title','slug','draft_revision')[:200]),'has_more':rows.count()>200})

    def post(self,request):
        result,replay = create_unit(request.user,MedicalCenter,request.data)
        response = Response(result,status=200 if replay else 201)
        if replay:
            response['Idempotency-Replayed'] = 'true'
        return response


@transaction.atomic
def create_unit(user, model, payload, center_id=None):
    require_editor(user)
    allowed = {'operation_id','client_id','title','summary','content'} | ({'hours'} if model is MedicalDepartment else set())
    if not isinstance(payload,dict) or set(payload)-allowed or not {'operation_id','client_id','title','content'} <= set(payload):
        raise CmsError('validation_error','Некорректные поля новой записи.')
    ident = uuid_value(payload['client_id'],'client_id')
    operation_id = uuid_value(payload['operation_id'],'operation_id')
    if any(key in payload and (not isinstance(payload[key],str) or len(payload[key])>limit)
           for key,limit in [('title',300),('summary',1000),('hours',500)]):
        raise CmsError('validation_error','Некорректные текстовые поля.')
    if not payload['title'].strip() or not isinstance(payload['content'],dict) or type(payload['content'].get('schemaVersion')) is not int or payload['content']['schemaVersion'] != 2:
        raise CmsError('validation_error','Нужны название и документ версии 2.')
    _, account = lock_site(user)
    require_editor(account)
    center = find_unit(MedicalCenter,center_id,lock=True) if model is MedicalDepartment else None
    resource = f'/api/cms/medical-centers/{center.pk}/departments/' if center else '/api/cms/medical-centers/'
    digest = hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    key = dict(user=account,method='POST',resource=resource,operation_id=operation_id)
    old = CmsOperation.objects.filter(**key).first()
    if old:
        if old.payload_hash != digest:
            raise CmsError('operation_payload_mismatch','Повторная операция содержит другие данные.',409)
        if old.status != 'completed':
            raise CmsError('operation_in_progress','Операция ещё выполняется.',409)
        return copy.deepcopy(old.result),True
    if model.objects.filter(pk=ident).exists():
        raise CmsError('client_id_conflict','Идентификатор уже занят. Существующая запись не изменена.',409)
    obj = model(id=ident,title=payload['title'].strip(),slug=('department-' if center else 'center-')+ident,
        summary=payload.get('summary',''),content=payload['content'],source_note='Создано сотрудником CMS из содержимого страницы.',
        **({'center':center,'hours':payload.get('hours','')} if center else {}))
    try:
        obj.save(force_insert=True)
    except (ValidationError,ValueError,TypeError,RecursionError) as error:
        raise CmsError('validation_error','Некорректное содержимое новой записи.') from error
    result = represent_unit(obj)
    if center is None:
        result['departments'] = []
    now = timezone.now()
    CmsOperation.objects.create(**key,payload_hash=digest,status='completed',result=result,response_status=201,
        completed_at=now,expires_at=now+timedelta(days=30))
    return result,False


class MedicalCenterDepartments(CmsAPIView):
    def get(self,request,pk):
        require_editor(request.user)
        center = find_unit(MedicalCenter,pk)
        query = request.query_params.get('q','')
        if len(query)>200:
            raise CmsError('validation_error','Слишком длинный поисковый запрос.')
        rows = center.departments.filter(title__icontains=query).order_by('title','id')
        return Response({'items':list(rows.values('id','title','slug','draft_revision')[:200]),'has_more':rows.count()>200})

    def post(self,request,pk):
        result,replay = create_unit(request.user,MedicalDepartment,request.data,center_id=pk)
        response = Response(result,status=200 if replay else 201)
        if replay:
            response['Idempotency-Replayed'] = 'true'
        return response


class MedicalUnit(CmsAPIView):
    model = MedicalCenter

    @transaction.atomic
    def get(self,request,pk):
        require_editor(request.user)
        # Coordinate the center and department drafts with the writer's lock.
        _, account = lock_site(request.user)
        require_editor(account)
        obj = find_unit(self.model,pk)
        result = represent_unit(obj)
        if self.model is MedicalCenter:
            departments = list(obj.departments.order_by('title','id')[:201])
            if len(departments)>200:
                raise CmsError('catalog_too_large','В центре больше 200 отделений. Требуется постраничный выбор.',409)
            result['departments'] = [represent_unit(row) for row in departments]
        return Response(result)

    def patch(self,request,pk):
        result,replay = update_unit(request.user,self.model,pk,request.data)
        response = Response(result)
        if replay:
            response['Idempotency-Replayed'] = 'true'
        return response


class MedicalDepartmentDetail(MedicalUnit):
    model = MedicalDepartment


@transaction.atomic
def publish_unit(user, model, pk, payload):
    require_editor(user)
    fields = {'operation_id', 'expected_revision', 'expected_published_revision'}
    if not isinstance(payload, dict) or set(payload) != fields:
        raise CmsError('validation_error', 'Некорректные параметры публикации.')
    operation_id = uuid_value(payload['operation_id'], 'operation_id')
    if (type(payload['expected_revision']) is not int or payload['expected_revision'] < 1
            or type(payload['expected_published_revision']) is not int or payload['expected_published_revision'] < 0):
        raise CmsError('validation_error', 'Некорректная версия записи.')
    _, account = lock_site(user)
    require_editor(account)
    obj = find_unit(model, pk, lock=True)
    resource = '/api/cms/medical-' + ('centers/' if model is MedicalCenter else 'departments/') + str(obj.pk) + '/publish/'
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    key = dict(user=account, method='POST', resource=resource, operation_id=operation_id)
    old = CmsOperation.objects.filter(**key).first()
    if old:
        if old.payload_hash != digest:
            raise CmsError('operation_payload_mismatch', 'Операция уже использована с другими данными.', 409)
        if old.status != 'completed':
            raise CmsError('operation_in_progress', 'Операция ещё выполняется.', 409)
        return copy.deepcopy(old.result), True
    if obj.draft_revision != payload['expected_revision'] or obj.published_revision != payload['expected_published_revision']:
        raise CmsError('revision_conflict', 'Запись или её публикация изменились. Обновите сведения перед публикацией.', 409)
    if isinstance(obj, MedicalDepartment):
        parent = find_unit(MedicalCenter, obj.center_id, lock=True)
        if not parent.published_revision or not parent.published_snapshot:
            raise CmsError('center_not_published', 'Сначала опубликуйте родительский центр в справочнике.', 409)
    # Capture only this unit. Neither page content nor child publications are changed.
    if obj.published_revision != obj.draft_revision:
        try:
            obj.full_clean()
            data = represent_unit(obj)
            names = {'id', 'kind', 'title', 'slug', 'summary', 'content', 'center_id', 'hours'}
            obj.published_snapshot = copy.deepcopy({k: v for k, v in data.items() if k in names})
            obj.published_revision = obj.draft_revision
            obj.published_at = timezone.now()
            obj.save(update_fields=['published_snapshot', 'published_revision', 'published_at', 'updated_at'])
        except (ValidationError, ValueError, TypeError, RecursionError) as error:
            raise CmsError('validation_error', 'Некорректное содержимое записи.') from error
    result = dict(id=str(obj.pk), title=obj.title, published_revision=obj.published_revision,
                  published_at=obj.published_at.isoformat())
    now = timezone.now()
    CmsOperation.objects.create(**key, payload_hash=digest, status='completed', result=result,
        response_status=200, completed_at=now, expires_at=now + timedelta(days=30))
    return result, False


class MedicalUnitPublish(CmsAPIView):
    model = MedicalCenter

    def post(self, request, pk):
        result, replay = publish_unit(request.user, self.model, pk, request.data)
        response = Response(result)
        if replay:
            response['Idempotency-Replayed'] = 'true'
        return response


class MedicalDepartmentPublish(MedicalUnitPublish):
    model = MedicalDepartment


class MedicalPublishedUnit(CmsAPIView):
    model = MedicalCenter

    def get(self, request, pk):
        require_editor(request.user)
        obj = find_unit(self.model, pk)
        if not obj.published_revision or not obj.published_snapshot:
            raise CmsError('unit_not_published', 'Запись ещё не опубликована в справочнике.', 409)
        result = copy.deepcopy(obj.published_snapshot)
        result.update(draft_revision=obj.published_revision, published_revision=obj.published_revision)
        if self.model is MedicalCenter:
            result['departments'] = []  # Applying a description must not import or replace the page's departments.
        return Response(result)


class MedicalPublishedDepartment(MedicalPublishedUnit):
    model = MedicalDepartment


class MedicalDirectoryReadiness(CmsAPIView):
    def post(self, request):
        require_editor(request.user)
        from .page_document import normalize_document
        from .medical_page_publication import directory_readiness
        payload = request.data
        if not isinstance(payload, dict) or set(payload) != {'content'}:
            raise CmsError('validation_error', 'Ожидается содержимое страницы для проверки.')
        try:
            content = payload['content']
            if not isinstance(content, dict) or type(content.get('schemaVersion')) is not int or content['schemaVersion'] != 2:
                raise ValueError('Expected document v2')
            document = normalize_document(content)
        except (ValueError, TypeError, KeyError, RecursionError) as error:
            raise CmsError('validation_error', 'Не удалось проверить некорректное содержимое страницы.') from error
        rows = directory_readiness(document)
        return Response({'records': rows, 'blocking_count': sum(row['blocking'] for row in rows),
                         'checked_at': timezone.now().isoformat()})
