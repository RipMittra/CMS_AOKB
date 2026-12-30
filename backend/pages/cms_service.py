"""Revision-aware draft operations. Publication is deliberately a separate stage."""
import copy
import hashlib
import json
import re
import uuid
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import Page, PagePublication, PagePlacementGrant, SiteConfiguration, CmsOperation
from .page_document import normalize_document

FIELDS = {'title', 'slug', 'parent', 'seo_title', 'seo_description', 'content'}
RESERVED = {'api', 'admin', 'builder', 'builder-preview', 'preview', '_nuxt', '__nuxt', 'media', '_ipx'}


class CmsError(Exception):
    def __init__(self, code, message, status=400, details=None):
        self.code, self.message, self.status, self.details = code, message, status, details or {}


def roles(user):
    if not user.is_authenticated:
        raise CmsError('authentication_required', 'Требуется вход в систему.', 401)
    if not user.is_active:
        raise CmsError('permission_denied', 'Доступ запрещён.', 403)
    result = set(user.groups.values_list('name', flat=True)) & {'Author', 'Editor', 'Administrator'}
    if not result:
        raise CmsError('permission_denied', 'Роль CMS не назначена.', 403)
    return result


def broad(user):
    return bool(roles(user) & {'Editor', 'Administrator'})


def permissions(user, page):
    r = roles(user)
    editor = bool(r & {'Editor', 'Administrator'})
    own = page.created_by_id == user.pk
    return dict(can_view=editor or own, can_edit=editor or own,
                can_publish=editor, can_unpublish=editor,
                can_delete='Administrator' in r,
                can_move=editor or (own and not page.children.exists()),
                can_set_home='Administrator' in r)


def accessible(user, pk, lock=False):
    roles(user)
    qs = Page.objects.select_for_update(of=('self',)) if lock else Page.objects.all()
    if not broad(user):
        qs = qs.filter(created_by=user)
    page = qs.filter(pk=pk, employee_record__isnull=True).first()
    if page is None:
        raise CmsError('page_not_found', 'Страница не найдена.', 404)
    return page


def path_for(page):
    segments, seen = [], set()
    current = page
    home_id = SiteConfiguration.objects.filter(pk=1).values_list('home_page_id', flat=True).first()
    while current is not None:
        if current.pk in seen:
            raise CmsError('invalid_parent', 'Обнаружен цикл страниц.', 409)
        seen.add(current.pk)
        if current.pk != home_id:
            segments.append(current.slug)
        current = current.parent
    path = '/' + '/'.join(reversed(segments)) + ('/' if segments else '')
    if len(path) > 1024:
        raise CmsError('validation_error', 'Путь превышает 1024 символа.')
    if path.split('/')[1] in RESERVED:
        raise CmsError('validation_error', 'Системный путь зарезервирован.')
    return path


def represent(user, page):
    path = path_for(page)
    pub = PagePublication.objects.filter(page=page).first()
    p = dict(version=0, is_active=False, path=None, source_revision=None, published_at=None)
    if pub:
        p.update(version=pub.publication_version, is_active=pub.is_active,
                 path=pub.path, source_revision=pub.source_revision,
                 published_at=pub.published_at.isoformat())
    return dict(id=page.pk, client_id=str(page.client_id), draft_revision=page.draft_revision,
                draft=dict(title=page.title, slug=page.slug, parent=page.parent_id, draft_path=path,
                           seo_title=page.seo_title, seo_description=page.seo_description, content=page.content),
                publication=p,
                site={'home_page_id':SiteConfiguration.objects.get(pk=1).home_page_id,
                      'structure_version':SiteConfiguration.objects.get(pk=1).structure_version},
                status=dict(has_unpublished_changes=not pub or page.draft_revision != pub.source_revision,
                            has_pending_path_changes=bool(pub and pub.path != path),
                            publication_state='draft' if not pub else ('published' if pub.is_active else 'unpublished')),
                permissions=permissions(user, page), created_at=page.created_at.isoformat(), updated_at=page.updated_at.isoformat())


def canonical_fields(data):
    if not isinstance(data, dict) or set(data) - FIELDS:
        raise CmsError('validation_error', 'Переданы неизвестные поля.')
    data = copy.deepcopy(data)
    for key in ('title', 'slug', 'seo_title', 'seo_description'):
        if key in data:
            value = data[key]
            if not isinstance(value, str):
                raise CmsError('validation_error', 'Поле должно быть строкой.', details={'field': key})
            if key == 'title':
                value = value.strip()
            if len(value) > (500 if key == 'seo_description' else 200) or (key in ('title', 'slug') and not value):
                raise CmsError('validation_error', 'Некорректная длина поля.', details={'field': key})
            if key == 'slug' and not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', value):
                raise CmsError('validation_error', 'Некорректный сегмент URL.')
            data[key] = value
    if 'parent' in data and data['parent'] is not None and (type(data['parent']) is not int or data['parent'] < 1):
        raise CmsError('validation_error', 'Некорректный родитель.')
    if 'content' in data:
        if not isinstance(data['content'], dict) or type(data['content'].get('schemaVersion')) is not int or data['content']['schemaVersion'] != 2:
            raise CmsError('validation_error', 'CMS API принимает документ версии 2.')
        try:
            data['content'] = normalize_document(data['content'])
        except (ValueError, TypeError, RecursionError) as exc:
            raise CmsError('validation_error', 'Некорректный документ блоков.') from exc
    return data


def uuid_value(value, field):
    try:
        if not isinstance(value, str):
            raise ValueError()
        return str(uuid.UUID(value))
    except (ValueError, AttributeError):
        raise CmsError('validation_error', 'Ожидается UUID.', details={'field': field})


def lock_site(user):
    # One structural lock also serializes idempotency registration across workers.
    SiteConfiguration.objects.get_or_create(pk=1)
    site = SiteConfiguration.objects.select_for_update().get(pk=1)
    user = get_user_model().objects.select_for_update().get(pk=user.pk)
    roles(user)
    return site, user


@transaction.atomic
def delete_page(user, pk, payload):
    if 'Administrator' not in roles(user):
        raise CmsError('permission_denied', 'Удалять страницы может администратор.', 403)
    if not isinstance(payload, dict) or any(type(payload.get(field)) is not int for field in
                                             ('expected_revision', 'expected_publication_version')):
        raise CmsError('validation_error', 'Требуется версия страницы.')
    site, user = lock_site(user)
    page = accessible(user, pk, lock=True)
    if not permissions(user, page)['can_delete']:
        raise CmsError('permission_denied', 'Недостаточно прав.', 403)
    publication = PagePublication.objects.filter(page=page).first()
    if (payload['expected_revision'] != page.draft_revision or
            payload['expected_publication_version'] != (publication.publication_version if publication else 0)):
        raise CmsError('revision_conflict', 'Страница изменилась. Сверьте серверную версию.', 409)
    if site.home_page_id == pk:
        raise CmsError('home_page', 'Сначала назначьте другую главную страницу.', 409)
    if page.children.exists():
        raise CmsError('has_children', 'Сначала перенесите или удалите дочерние страницы.', 409)
    if publication and publication.is_active:
        raise CmsError('published', 'Сначала снимите страницу с публикации.', 409)
    if publication:
        publication.delete()
    page.delete()
    site.structure_version += 1
    site.save(update_fields=['structure_version'])


def check_parent(user, page, parent_id):
    if parent_id is None:
        return None
    parent = Page.objects.filter(pk=parent_id).first()
    if parent is None:
        raise CmsError('parent_not_found', 'Родитель не найден.', 404)
    if not broad(user):
        grants = PagePlacementGrant.objects.filter(parent=parent).filter(Q(user=user) | Q(group__in=user.groups.all()))
        if not grants.exists():
            raise CmsError('parent_not_found', 'Родитель не найден.', 404)
    cur, seen = parent, set()
    while cur:
        if cur.pk == page.pk or cur.pk in seen:
            raise CmsError('invalid_parent', 'Нельзя переместить страницу в собственное поддерево.', 409)
        seen.add(cur.pk)
        cur = cur.parent
    return parent


def check_paths(page):
    pending = [page]
    while pending:
        node = pending.pop()
        path_for(node)
        pending.extend(node.children.all())


@transaction.atomic
def write_draft(user, payload, pk=None):
    roles(user)
    if not isinstance(payload, dict):
        raise CmsError('validation_error', 'Ожидается JSON-объект.')
    creating = pk is None
    allowed = {'operation_id', 'client_id'} | FIELDS if creating else {'operation_id', 'expected_revision', 'changes'}
    if set(payload) - allowed:
        raise CmsError('validation_error', 'Переданы неизвестные поля.')
    operation_id = uuid_value(payload.get('operation_id'), 'operation_id')
    if creating:
        client_id = uuid_value(payload.get('client_id'), 'client_id')
        data = canonical_fields({k:v for k,v in payload.items() if k in FIELDS})
        if not {'title','slug'} <= set(data):
            raise CmsError('validation_error', 'Необходимы название и slug.')
        data = {'parent':None, 'seo_title':'', 'seo_description':'', 'content':{'schemaVersion':2,'blocks':[]}, **data}
        fingerprint = {'client_id':client_id, **data}
    else:
        revision = payload.get('expected_revision')
        if type(revision) is not int or revision < 1:
            raise CmsError('validation_error', 'Необходима положительная expected_revision.')
        data = canonical_fields(payload.get('changes'))
        if not data:
            raise CmsError('validation_error', 'Нет изменений.')
        fingerprint = {'expected_revision':revision, 'changes':data}
    digest = hashlib.sha256(json.dumps(fingerprint,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    site, user = lock_site(user)
    page = None if creating else accessible(user, pk, lock=True)
    resource = '/api/cms/pages/' if creating else f'/api/cms/pages/{pk}/'
    key = dict(user=user, method='POST' if creating else 'PATCH', resource=resource, operation_id=operation_id)
    old = CmsOperation.objects.filter(**key).first()
    if old and old.status == 'completed' and old.expires_at <= timezone.now():
        old.delete()
        old = None
    if old:
        if old.payload_hash != digest:
            raise CmsError('operation_payload_mismatch', 'Идентификатор операции использован с другими параметрами.', 409)
        if old.status != 'completed':
            raise CmsError('operation_in_progress', 'Операция ещё выполняется.', 409, {'retry_after_seconds':2})
        page = accessible(user, old.result['id'])
        result = copy.deepcopy(old.result)
        result['permissions'] = permissions(user, page)
        return result, 200, True
    if creating:
        if Page.objects.filter(client_id=client_id).exists():
            raise CmsError('client_id_conflict', 'UUID страницы уже зарегистрирован.', 409)
        page = Page(created_by=user, client_id=client_id)
    elif page.draft_revision != revision:
        raise CmsError('revision_conflict', 'Черновик изменился на сервере. Изменения запроса не применены.',409,
                       {'page_id':page.pk,'expected_revision':revision,'current_revision':page.draft_revision})
    structural = creating or any(k in data and data[k] != (page.parent_id if k == 'parent' else getattr(page,k)) for k in ('parent','slug'))
    if structural and not creating and not permissions(user,page)['can_move']:
        raise CmsError('permission_denied','Изменение адреса раздела недоступно.',403)
    if not creating and site.home_page_id==page.pk and data.get('parent',page.parent_id) is not None:
        raise CmsError('invalid_parent','Главная должна оставаться в корне структуры.',409)
    if creating or 'parent' in data:
        parent_id = data.get('parent')
        page.parent = check_parent(user,page,parent_id)
    changed = creating
    for k,v in data.items():
        if k != 'parent':
            changed |= getattr(page,k) != v
            setattr(page,k,v)
        else:
            changed |= structural
    siblings = Page.objects.filter(parent_id=page.parent_id,slug=page.slug)
    if page.pk:
        siblings = siblings.exclude(pk=page.pk)
    if siblings.exists():
        raise CmsError('draft_path_conflict', 'Сегмент занят у выбранного родителя.',409)
    if changed:
        if not creating:
            page.draft_revision += 1
        page.save()
    check_paths(page)
    if structural:
        site.structure_version += 1
        site.save(update_fields=['structure_version'])
    result = represent(user,page)
    now = timezone.now()
    CmsOperation.objects.create(**key,payload_hash=digest,status='completed',result=result,
                                response_status=201 if creating else 200,completed_at=now,expires_at=now+timedelta(days=30))
    return result, 201 if creating else 200, False


@transaction.atomic
def read_draft(user, pk):
    roles(user)
    _, user = lock_site(user)
    return represent(user, accessible(user,pk))


@transaction.atomic
def list_drafts(user):
    roles(user)
    _, user = lock_site(user)
    pages = Page.objects.filter(employee_record__isnull=True).order_by('pk')
    if not broad(user):
        pages = pages.filter(created_by=user)
    return [represent(user,page) for page in pages]


@transaction.atomic
def list_link_options(user):
    roles(user)
    _, user = lock_site(user)
    publications = {p.page_id:p for p in PagePublication.objects.filter(is_active=True, page__employee_record__isnull=True).order_by('path')}
    result = [dict(id=f'published-{p.page_id}',title=p.title,path=p.path,state='published') for p in publications.values()]
    pages = Page.objects.filter(employee_record__isnull=True) if broad(user) else Page.objects.filter(created_by=user, employee_record__isnull=True)
    for page in pages.order_by('pk'):
        pub = publications.get(page.pk)
        path = path_for(page)
        if not pub or pub.source_revision != page.draft_revision or pub.path != path:
            result.append(dict(id=f'draft-{page.pk}',title=page.title,path=path,state='draft'))
    return result


@transaction.atomic
def allowed_parents(user):
    roles(user)
    _, user = lock_site(user)
    pages = Page.objects.filter(employee_record__isnull=True).order_by('pk')
    if not broad(user):
        pages = pages.filter(Q(placement_grants__user=user) | Q(placement_grants__group__in=user.groups.all())).distinct()
    return [dict(id=p.pk,title=p.title,path=path_for(p)) for p in pages]


@transaction.atomic
def change_publication(user, pk, payload, publish=True):
    roles(user)
    required = {'operation_id','expected_publication_version'} | ({'expected_revision'} if publish else set())
    if not isinstance(payload,dict) or set(payload) != required:
        raise CmsError('validation_error','Некорректные параметры публикации.')
    operation_id = uuid_value(payload['operation_id'],'operation_id')
    version = payload['expected_publication_version']
    if type(version) is not int or version < 0:
        raise CmsError('validation_error','Некорректная версия публикации.')
    if publish and (type(payload['expected_revision']) is not int or payload['expected_revision'] < 1):
        raise CmsError('validation_error','Некорректная ревизия черновика.')
    _, user = lock_site(user)
    if not broad(user):
        raise CmsError('permission_denied','Публикация доступна редактору и администратору.',403)
    page = accessible(user,pk,lock=True)
    action = 'publish' if publish else 'unpublish'
    key = dict(user=user,method='POST',resource=f'/api/cms/pages/{pk}/{action}/',operation_id=operation_id)
    fingerprint = {**payload,'operation_id':operation_id}
    digest = hashlib.sha256(json.dumps(fingerprint,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    now = timezone.now()
    old = CmsOperation.objects.filter(**key).first()
    if old and old.status == 'completed' and old.expires_at <= now:
        old.delete()
        old = None
    if old:
        if old.payload_hash != digest:
            raise CmsError('operation_payload_mismatch','Идентификатор операции использован с другими параметрами.',409)
        if old.status != 'completed':
            raise CmsError('operation_in_progress','Операция ещё выполняется.',409,{'retry_after_seconds':2})
        result = copy.deepcopy(old.result)
        result['permissions'] = permissions(user,page)
        return result, True
    pub = PagePublication.objects.select_for_update().filter(page=page).first()
    current_version = pub.publication_version if pub else 0
    if current_version != version:
        raise CmsError('publication_version_conflict','Состояние публикации изменилось.',409,
                       {'expected_publication_version':version,'current_publication_version':current_version})
    if publish:
        if page.draft_revision != payload['expected_revision']:
            raise CmsError('revision_conflict','Черновик изменился на сервере.',409,
                           {'expected_revision':payload['expected_revision'],'current_revision':page.draft_revision})
        document = canonical_fields({'content':page.content})['content']
        from .medical_page_publication import check_directory_publication
        check_directory_publication(document)
        path = path_for(page)
        ancestor = page.parent
        while ancestor:
            ancestor_pub = PagePublication.objects.filter(page=ancestor).first()
            if ancestor_pub and ancestor_pub.path != path_for(ancestor):
                raise CmsError('ancestor_path_unpublished','Адрес зависит от неопубликованного изменения предка.',409)
            ancestor = ancestor.parent
        if not pub or path != pub.path:
            pending = list(page.children.all())
            while pending:
                child = pending.pop()
                child_pub = PagePublication.objects.filter(page=child).first()
                if child_pub and child_pub.path != path_for(child):
                    raise CmsError('subtree_publication_required','Требуется согласованная публикация адресов раздела.',409)
                pending.extend(child.children.all())
        from .models import ServicePublication
        service_path=re.fullmatch(r'/services/([a-z0-9]+(?:-[a-z0-9]+)*)/',path)
        if service_path and ServicePublication.objects.filter(slug=service_path[1]).exists():
            raise CmsError('path_conflict','Адрес закреплён за услугой.',409)
        if PagePublication.objects.filter(path=path).exclude(page=page).exists():
            raise CmsError('path_conflict','Адрес закреплён за другой страницей.',409)
        if pub and pub.path != path:
            raise CmsError('public_path_change_blocked','Изменение опубликованного адреса пока недоступно.',409)
        if pub is None:
            pub = PagePublication(page=page)
        pub.title, pub.path, pub.content = page.title, path, document
        pub.seo_title, pub.seo_description = page.seo_title, page.seo_description
        pub.source_revision = page.draft_revision
        pub.publication_version = current_version + 1
        pub.published_at, pub.published_by, pub.is_active = now, user, True
        pub.save()
    else:
        if pub is None:
            raise CmsError('publication_not_found','Страница ещё не публиковалась.',409)
        if pub.is_active:
            pub.is_active = False
            pub.publication_version += 1
            pub.save(update_fields=['is_active','publication_version'])
    result = represent(user,page)
    CmsOperation.objects.create(**key,payload_hash=digest,status='completed',result=result,response_status=200,
                                completed_at=now,expires_at=now+timedelta(days=30))
    return result, False


def public_data(pub):
    # Only snapshot fields may cross this boundary; never follow page for content.
    from .contact_directory import contact_public_content
    content = contact_public_content(pub) if pub.path == '/contacts/' else pub.content
    return dict(id=pub.page_id,title=pub.title,path=pub.path,content=content,
                seo_title=pub.seo_title,seo_description=pub.seo_description,
                publication_version=pub.publication_version,published_at=pub.published_at.isoformat())


def with_breadcrumbs(data):
    # Derive ancestors from published paths only. Draft moves must stay private.
    path = data['path']
    if path in ('/', '/for-patients/'):
        return {**data, 'breadcrumbs': []}
    parts = path.strip('/').split('/')
    parents = ['/' + '/'.join(parts[:i]) + '/' for i in range(1, len(parts))]
    if path == '/employee/':
        parents = ['/specialists/']
    parents = [url for url in parents if url != '/for-patients/']
    titles = dict(PagePublication.objects.filter(
        is_active=True, path__in=parents, page__employee_record__isnull=True,
    ).values_list('path', 'title'))
    crumbs = [{'title': 'Главная', 'path': '/'}]
    crumbs.extend({'title': titles[url], 'path': url} for url in parents if url in titles)
    crumbs.append({'title': data['title'], 'path': path})
    return {**data, 'breadcrumbs': crumbs}


def resolve_public_page(raw_path):
    if not isinstance(raw_path,str) or not raw_path.startswith('/'):
        raise CmsError('validation_error','Необходим полный путь страницы.')
    path = raw_path.lower()
    if path != '/':
        path = path.rstrip('/') + '/'
    if len(path)>1024 or not re.fullmatch(r'/(?:[a-z0-9]+(?:-[a-z0-9]+)*/)*',path):
        raise CmsError('validation_error','Некорректный путь страницы.')
    pub = PagePublication.objects.filter(is_active=True,path=path,page__employee_record__isnull=True).first()
    if pub is None:
        service_path=re.fullmatch(r'/services/([a-z0-9]+(?:-[a-z0-9]+)*)/',path)
        if service_path:
            from .service_publication import public_service
            return with_breadcrumbs(public_service(service_path[1]))
        raise CmsError('page_not_found','Страница не найдена.',404)
    return with_breadcrumbs(public_data(pub))


@transaction.atomic
def set_home_page(user, pk, payload):
    roles(user)
    fields={'operation_id','expected_revision','expected_publication_version','expected_structure_version'}
    optional={'previous_home_path','expected_previous_publication_version'}
    if not isinstance(payload,dict) or set(payload)-fields-optional or not fields <= set(payload):
        raise CmsError('validation_error','Некорректные параметры назначения главной.')
    op=uuid_value(payload['operation_id'],'operation_id')
    for field in fields-{'operation_id'}:
        if type(payload[field]) is not int or payload[field]<0:
            raise CmsError('validation_error','Некорректная версия.',details={'field':field})
    if payload['expected_revision']<1:
        raise CmsError('validation_error','Необходима положительная ревизия.')
    if 'expected_previous_publication_version' in payload and (type(payload['expected_previous_publication_version']) is not int or payload['expected_previous_publication_version']<1):
        raise CmsError('validation_error','Некорректная версия прежней главной.')
    site,user=lock_site(user)
    if 'Administrator' not in roles(user):
        raise CmsError('permission_denied','Назначение главной доступно администратору CMS.',403)
    page=accessible(user,pk,lock=True)
    key=dict(user=user,method='POST',resource=f'/api/cms/pages/{pk}/set-home/',operation_id=op)
    digest=hashlib.sha256(json.dumps({**payload,'operation_id':op},sort_keys=True,separators=(',',':')).encode()).hexdigest()
    now=timezone.now()
    old=CmsOperation.objects.filter(**key).first()
    if old and old.expires_at and old.expires_at<=now:
        old.delete(); old=None
    if old:
        if old.payload_hash!=digest:
            raise CmsError('operation_payload_mismatch','Параметры операции изменились.',409)
        if old.status!='completed':
            raise CmsError('operation_in_progress','Операция ещё выполняется.',409)
        result=copy.deepcopy(old.result); result['permissions']=permissions(user,page)
        return result,True
    if site.structure_version!=payload['expected_structure_version']:
        raise CmsError('structure_version_conflict','Структура сайта изменилась.',409)
    if page.draft_revision!=payload['expected_revision']:
        raise CmsError('revision_conflict','Черновик изменился.',409)
    if page.parent_id is not None:
        raise CmsError('invalid_parent','Главная должна находиться в корне структуры.',409)
    pub=PagePublication.objects.filter(page=page).first()
    if (pub.publication_version if pub else 0)!=payload['expected_publication_version']:
        raise CmsError('publication_version_conflict','Публикация изменилась.',409)
    previous=site.home_page if site.home_page_id and site.home_page_id!=pk else None
    previous_pub=PagePublication.objects.filter(page=previous).first() if previous else None
    if previous and (not previous_pub or payload.get('expected_previous_publication_version')!=previous_pub.publication_version):
        raise CmsError('previous_home_conflict','Требуется актуальная версия прежней главной.',409)
    from .medical_page_publication import check_directory_publication
    check_directory_publication(canonical_fields({'content':page.content})['content'])
    site.home_page=page
    site.save(update_fields=['home_page'])
    # A homepage change must not silently move published descendants.
    for root in [page]+([previous] if previous else []):
        pending=list(root.children.all())
        while pending:
            child=pending.pop()
            child_pub=PagePublication.objects.filter(page=child).first()
            if child_pub and child_pub.path!=path_for(child):
                raise CmsError('subtree_publication_required','Изменяются адреса опубликованных потомков.',409)
            pending.extend(child.children.all())
    if previous:
        target=path_for(previous)
        if payload.get('previous_home_path')!=target:
            raise CmsError('previous_home_path_required','Подтвердите новый адрес прежней главной.',409,{'required_path':target})
        if PagePublication.objects.filter(path=target).exclude(page=previous).exists():
            raise CmsError('path_conflict','Новый адрес прежней главной занят.',409)
        previous_pub.path=target
        previous_pub.publication_version+=1
        previous_pub.published_at=now
        previous_pub.published_by=user
        previous_pub.save()
    if PagePublication.objects.filter(path='/').exclude(page=page).exists():
        raise CmsError('path_conflict','Корневой адрес закреплён за другой страницей.',409)
    content=canonical_fields({'content':page.content})['content']
    if pub is None: pub=PagePublication(page=page)
    pub.title,pub.content,pub.path=page.title,content,'/'
    pub.seo_title,pub.seo_description=page.seo_title,page.seo_description
    pub.source_revision=page.draft_revision
    pub.publication_version=payload['expected_publication_version']+1
    pub.published_at,pub.published_by,pub.is_active=now,user,True
    pub.save()
    site.structure_version+=1;site.save(update_fields=['structure_version'])
    result=represent(user,page)
    CmsOperation.objects.create(**key,payload_hash=digest,status='completed',result=result,response_status=200,
        completed_at=now,expires_at=now+timedelta(days=30))
    return result,False
