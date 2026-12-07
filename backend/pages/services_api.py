"""Editor-only service drafts. No public or publication endpoints in this stage."""
import copy
import hashlib
import json
from datetime import timedelta
from django.db import transaction, IntegrityError
from django.db.models import F, Q
from django.utils import timezone
from django.utils.text import slugify
from django.core.exceptions import ValidationError
from rest_framework.response import Response
from .cms_api import CmsAPIView
from .cms_service import CmsError, lock_site, uuid_value
from .medical_units_api import require_editor
from .models import Service, ServiceCategory, ServiceVariant, ServiceLocation, MedicalDepartment, CmsOperation, PagePublication, ServicePublication
from .service_validation import normalize_service, obj, text, FIELDS

SCALARS=['title','slug','official_title','summary','search_aliases','content','conditions','referral_required','age_note','required_documents','sources','review_note','instructions','price_links']
def represent(service):
    draft={key:copy.deepcopy(getattr(service,key)) for key in SCALARS}
    draft['category_ids']=sorted(str(x) for x in service.categories.values_list('id',flat=True))
    draft['variants']=[dict(id=str(v.id),title=v.title,summary=v.summary) for v in service.variants.all()]
    draft['locations']=[dict(id=str(v.id),department_id=str(v.department_id) if v.department_id else None,
        unit_label=v.unit_label,address=v.address,room=v.room,appointment_hours=v.appointment_hours,opening_hours=v.opening_hours,contact_ref=v.contact_ref,
        sources=v.sources,variant_ids=sorted(str(x) for x in v.variants.values_list('id',flat=True))) for v in service.locations.all()]
    pub=ServicePublication.objects.filter(service=service).first()
    return dict(id=str(service.id),draft_revision=service.draft_revision,draft=draft,publication=None if pub is None else dict(active=pub.is_active,version=pub.publication_version,source_revision=pub.source_revision,path='/services/'+pub.slug+'/'))

def payload(request):
    if len(request._request.body)>1024*1024:raise CmsError('validation_error','Запрос превышает 1 MiB.')
    return request.data

def replay(user,method,resource,operation,data):
    key=dict(user=user,method=method,resource=resource,operation_id=operation)
    digest=hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    old=CmsOperation.objects.filter(**key).first()
    if old and old.expires_at and old.expires_at<=timezone.now():old.delete();old=None
    if old:
        if old.payload_hash!=digest:raise CmsError('operation_payload_mismatch','Повтор операции содержит другие данные.',409)
        if old.status!='completed':raise CmsError('operation_in_progress','Операция ещё выполняется.',409)
        return key,digest,copy.deepcopy(old.result)
    return key,digest,None

def complete(key,digest,result,status):
    now=timezone.now()
    CmsOperation.objects.create(**key,payload_hash=digest,status='completed',result=result,response_status=status,
        completed_at=now,expires_at=now+timedelta(days=30))

def check_contact(ref):
    if ref is None:return
    pub=PagePublication.objects.select_for_update().filter(path='/contacts/',is_active=True,publication_version=ref['publication_version']).first()
    def contains(blocks):
        for block in blocks:
            if block.get('hidden') or block['type']=='catalog':continue
            if block['id']==ref['block_id'] and block['type']=='contactDirectory':
                return any(e.get('id')==ref['entry_id'] and e.get('name','').strip() for e in block.get('data',{}).get('entries',[]))
            if contains(block.get('children',[])):return True
        return False
    if pub is None or not contains(pub.content['blocks']):raise ValueError('Контакт не найден в выбранной публикации. Выберите актуальную запись.')

def persist(service,draft):
    pub=ServicePublication.objects.filter(service_id=service.pk).first()
    if pub and pub.slug!=draft['slug']:raise CmsError('path_locked','После первой публикации адрес услуги закреплён.',409)
    if ServicePublication.objects.filter(slug=draft['slug']).exclude(service_id=service.pk).exists():raise CmsError('path_conflict','Адрес закреплён за другой услугой.',409)
    from .models import PriceItem
    for link in draft['price_links']:
        if not PriceItem.objects.filter(pk=link['item_id'],revision_id=link['revision_id']).exists():raise ValueError('Позиция не принадлежит выбранной редакции прейскуранта.')
    if Service.objects.exclude(pk=service.pk).filter(slug=draft['slug']).exists() or PagePublication.objects.filter(path='/services/'+draft['slug']+'/',is_active=True).exists():
        raise CmsError('path_conflict','Адрес услуги уже занят.',409)
    category_ids=draft['category_ids']
    if ServiceCategory.objects.filter(id__in=category_ids).count()!=len(category_ids):raise ValueError('Направление не найдено.')
    for model,field in [(ServiceVariant,'variants'),(ServiceLocation,'locations')]:
        if model.objects.filter(id__in=[r['id'] for r in draft[field]]).exclude(service_id=service.pk).exists():raise ValueError('Запись принадлежит другой услуге.')
    for place in draft['locations']:
        if place['department_id'] and not MedicalDepartment.objects.filter(pk=place['department_id']).exists():raise ValueError('Подразделение не найдено.')
        check_contact(place['contact_ref'])
    for key in SCALARS:setattr(service,key,draft[key])
    service.full_clean();service.save();service.categories.set(category_ids)
    for order,row in enumerate(draft['variants']):ServiceVariant.objects.update_or_create(id=row['id'],defaults={**{k:v for k,v in row.items() if k!='id'},'service':service,'order':order})
    for order,row in enumerate(draft['locations']):
        place,_=ServiceLocation.objects.update_or_create(id=row['id'],defaults={**{k:v for k,v in row.items() if k not in ('id','variant_ids')},'service':service,'order':order})
        place.variants.set(row['variant_ids'])
    service.locations.exclude(pk__in=[x['id'] for x in draft['locations']]).delete()
    service.variants.exclude(pk__in=[x['id'] for x in draft['variants']]).delete()

@transaction.atomic
def write(user,data,pk=None):
    require_editor(user)
    obj(data,{'operation_id','client_id','draft'} if pk is None else {'operation_id','expected_revision','changes'},
        ['operation_id','client_id','draft'] if pk is None else ['operation_id','expected_revision','changes'])
    operation=uuid_value(data['operation_id'],'operation_id')
    _,account=lock_site(user);require_editor(account)
    method='POST' if pk is None else 'PATCH';resource='/api/cms/services/'+(str(pk)+'/' if pk else '')
    key,digest,old=replay(account,method,resource,operation,data)
    if old is not None:return old,200,True
    if pk is None:
        client=uuid_value(data['client_id'],'client_id')
        if Service.objects.filter(pk=client).exists():raise CmsError('client_id_conflict','Такая услуга уже существует.',409)
        service=Service(id=client)
        raw=copy.deepcopy(data['draft']);obj(raw,FIELDS,['title','content'])
        raw.setdefault('slug',slugify(text(raw['title'],300,True)) or 'service-'+str(client)[:8])
    else:
        revision=data['expected_revision']
        if type(revision) is not int or revision<1:raise ValueError('Некорректная ревизия.')
        service=Service.objects.select_for_update().filter(pk=pk).first()
        if service is None:raise CmsError('service_not_found','Услуга не найдена.',404)
        if service.draft_revision!=revision:raise CmsError('revision_conflict','Услугу изменил другой сотрудник. Получите актуальную версию.',409,{'current_revision':service.draft_revision})
        changes=data['changes']
        if not isinstance(changes,dict) or not changes:raise ValueError('Укажите изменяемые поля.')
        raw=represent(service)['draft'];raw.update(changes)
        service.draft_revision+=1
    draft=normalize_service(raw);persist(service,draft)
    result=represent(service);status=201 if pk is None else 200;complete(key,digest,result,status)
    return result,status,False

class ServiceBase(CmsAPIView):
    def initial(self,request,*args,**kwargs):
        # Cache the bounded body before session/CSRF authentication can parse
        # request.POST and consume the stream. payload() reuses this cache.
        if len(request._request.body)>1024*1024:
            raise CmsError('validation_error','Запрос превышает 1 MiB.')
        super().initial(request,*args,**kwargs)

    def handle_exception(self,error):
        if isinstance(error,IntegrityError):
            error=CmsError('write_conflict','Запись или её адрес изменились. Обновите сведения и повторите сохранение.',409)
        if isinstance(error,(ValueError,TypeError,KeyError,ValidationError,RecursionError)):
            error=CmsError('validation_error','Некорректные сведения услуги. Проверьте поля и связанные записи.')
        return super().handle_exception(error)

class Services(ServiceBase):
    def get(self,request):
        require_editor(request.user)
        q=request.query_params.get('q','');text(q,200)
        limit=request.query_params.get('limit','50')
        if not limit.isdecimal() or not 1<=int(limit)<=100:raise ValueError('Некорректный размер списка.')
        # Bounded initial list; cursor support is deliberately not pretended.
        if request.query_params.get('cursor'):raise ValueError('Курсор будет подключён при реализации каталога.')
        active = Q(publication__is_active=True)
        current = Q(publication__source_revision=F('draft_revision'))
        filters = {
            '': Q(),
            'draft': Q(publication__isnull=True),
            'published': active & current,
            'changes': active & ~current,
            'unpublished': Q(publication__is_active=False),
        }
        state = request.query_params.get('publication_state', '')
        if state not in filters:
            raise ValueError('Неизвестный статус публикации.')
        count = int(limit)
        matches = Q(title__icontains=q) | Q(official_title__icontains=q)
        rows = list(Service.objects.filter(matches & filters[state])
                    .select_related('publication').defer('content', 'publication__content')
                    .order_by('title', 'id')[:count+1])
        items = []
        for row in rows[:count]:
            publication = getattr(row, 'publication', None)
            if publication is None:
                status = 'draft'
            elif not publication.is_active:
                status = 'unpublished'
            elif publication.source_revision != row.draft_revision:
                status = 'changes'
            else:
                status = 'published'
            items.append(dict(id=str(row.pk), title=row.title, slug=row.slug,
                              draft_revision=row.draft_revision, state='draft', publication_state=status))
        return Response({'items': items, 'has_more': len(rows)>count})
    def post(self,request):
        result,status,repeat=write(request.user,payload(request));response=Response(result,status=status)
        if repeat:response['Idempotency-Replayed']='true'
        return response

class ServiceDetail(ServiceBase):
    def get(self,request,pk):
        require_editor(request.user);row=Service.objects.filter(pk=pk).first()
        if row is None:raise CmsError('service_not_found','Услуга не найдена.',404)
        return Response(represent(row))
    def patch(self,request,pk):
        result,status,repeat=write(request.user,payload(request),pk);response=Response(result,status=status)
        if repeat:response['Idempotency-Replayed']='true'
        return response

class ServiceCategories(ServiceBase):
    def get(self,request):
        require_editor(request.user)
        return Response({'items':[dict(id=str(r.pk),title=r.title,slug=r.slug) for r in ServiceCategory.objects.all()[:100]],'limit':100})
    @transaction.atomic
    def post(self,request):
        require_editor(request.user);data=payload(request)
        obj(data,{'operation_id','client_id','title','slug'},['operation_id','client_id','title','slug'])
        operation=uuid_value(data['operation_id'],'operation_id');client=uuid_value(data['client_id'],'client_id')
        _,user=lock_site(request.user);require_editor(user)
        key,digest,old=replay(user,'POST','/api/cms/service-categories/',operation,data)
        if old is not None:
            response=Response(old);response['Idempotency-Replayed']='true';return response
        title=text(data['title'],300,True);slug=text(data['slug'],200,True)
        if ServiceCategory.objects.filter(Q(pk=client)|Q(slug=slug)).exists():raise CmsError('category_conflict','Такое направление или его адрес уже существует.',409)
        row=ServiceCategory(id=client,title=title,slug=slug);row.full_clean();row.save()
        result=dict(id=str(row.pk),title=row.title,slug=row.slug);complete(key,digest,result,201)
        return Response(result,status=201)
