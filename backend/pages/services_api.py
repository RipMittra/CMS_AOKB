"""Editor-only service drafts. No public or publication endpoints in this stage."""
import copy
import hashlib
import json
import uuid
from datetime import timedelta
from django.conf import settings
from django.db import transaction, IntegrityError
from django.db.models import F, Q
from zoneinfo import ZoneInfo
from nsi.models import NsiMedicalService
from nsi.repository import resolve_current, represent as represent_nsi
from nsi.services.parser import normalize_code
from django.utils import timezone
from django.utils.text import slugify
from django.core.exceptions import ValidationError
from rest_framework.response import Response
from .cms_api import CmsAPIView
from .cms_service import CmsError, lock_site, uuid_value
from .medical_units_api import require_editor
from .models import Service, ServiceCategory, ServiceVariant, ServiceLocation, MedicalDepartment, CmsOperation, PagePublication, ServicePublication
from .service_validation import normalize_service, obj, text, FIELDS

SCALARS=['title','slug','official_title','summary','manual_price','manual_price_origin','search_aliases','content','conditions','referral_required','age_note','required_documents','sources','review_note','instructions','price_links']
def nsi_data(row):
    value=represent_nsi(row)
    if value.get('date_out'): value['date_out']=value['date_out'].isoformat()
    return value


def selected_nsi(pk):
    if type(pk) is not int or not 1<=pk<=9223372036854775807:
        raise CmsError('nsi_required','Выберите медицинскую запись НСИ.')
    row=NsiMedicalService.objects.filter(pk=pk).first()
    current=resolve_current(row) if row else None
    if not current or current.pk != row.pk:
        raise CmsError('nsi_inactive','Выберите действующую запись текущей версии НСИ.')
    return row


def current_price_items():
    from .price_resolver import current_items
    return current_items()


def price_option(row, current=None):
    return dict(id=str(row.pk),revision_id=str(row.revision_id),
        position_id=str(row.position_id) if row.position_id else None,
        title=row.title,code=row.code,amount=format(row.amount,'.2f'),unit=row.unit,
        service_type=row.service_type,nsi=nsi_data(row.nsi) if row.nsi_id else None,
        current=price_is_current(row) if current is None else current,revision_title=row.revision.title)


def price_is_current(row):
    from .prices_api import price_current
    return price_current(row.revision)


def same_classification(service_nsi, kind, item):
    if kind=='nonmedical':
        return item.service_type=='nonmedical' and not item.nsi_id
    if kind!='medical' or item.service_type!='medical' or not service_nsi or not item.nsi_id:
        return False
    left,right=resolve_current(service_nsi),resolve_current(item.nsi)
    return bool(left and right and left.pk==right.pk)


def source_defaults(raw, source):
    """Server derives initial classification from the selected database row."""
    obj(source,{'type','nsi_id','item_id'},['type'])
    mode=source['type']
    if mode=='nsi':
        if set(source)!={'type','nsi_id'}: raise ValueError('Некорректный источник.')
        row=selected_nsi(source['nsi_id'])
        raw.update(service_type='medical',nsi_id=row.pk)
        raw.setdefault('title',row.name[:300])
    elif mode=='price':
        if set(source)!={'type','item_id'}: raise ValueError('Некорректный источник.')
        item=current_price_items().select_related('nsi','revision').filter(pk=uuid_value(source['item_id'],'item_id')).first()
        if not item or not item.position_id or item.service_type not in ('medical','nonmedical'):
            raise CmsError('price_not_found','Выберите проверенную действующую ценовую позицию.')
        row=resolve_current(item.nsi) if item.nsi_id else None
        if item.service_type=='medical' and not row:
            raise CmsError('nsi_inactive','У ценовой позиции нет действующего соответствия НСИ.')
        raw.update(service_type=item.service_type,nsi_id=row.pk if row else None)
        raw.setdefault('title',item.title[:300])
        raw.setdefault('conditions','paid')
        # The editor may add more prices; the source itself must be linked.
        if 'price_links' not in raw or raw['price_links']==[]:
            raw['price_links']=[dict(id=str(uuid.uuid4()),revision_id=str(item.revision_id),item_id=str(item.pk),variant_ids=[])]
        elif not isinstance(raw['price_links'],list) or not any(isinstance(link,dict) and link.get('item_id')==str(item.pk) for link in raw['price_links']):
            raise CmsError('price_not_found','Сохраните выбранную исходную цену в списке связей.')
    elif mode=='manual':
        if set(source)!={'type'} or raw.get('service_type') not in ('medical','nonmedical'):
            raise CmsError('nsi_required','Укажите тип услуги.')
    else: raise ValueError('Неизвестный источник услуги.')


def represent(service):
    draft={key:copy.deepcopy(getattr(service,key)) for key in SCALARS}
    draft['manual_price']=str(draft['manual_price']) if draft['manual_price'] is not None else None
    draft['service_type']=service.service_type
    draft['nsi_id']=service.nsi_id
    draft['category_ids']=sorted(str(x) for x in service.categories.values_list('id',flat=True))
    draft['variants']=[dict(id=str(v.id),title=v.title,summary=v.summary) for v in service.variants.all()]
    draft['locations']=[dict(id=str(v.id),department_id=str(v.department_id) if v.department_id else None,
        unit_label=v.unit_label,address=v.address,room=v.room,appointment_hours=v.appointment_hours,opening_hours=v.opening_hours,contact_ref=v.contact_ref,
        sources=v.sources,variant_ids=sorted(str(x) for x in v.variants.values_list('id',flat=True))) for v in service.locations.all()]
    pub=ServicePublication.objects.filter(service=service).first()
    return dict(id=str(service.id),draft_revision=service.draft_revision,draft=draft,
                nsi=nsi_data(service.nsi) if service.nsi_id else None,
                nsi_current=bool(service.nsi_id and resolve_current(service.nsi)),publication=None if pub is None else dict(active=pub.is_active,version=pub.publication_version,source_revision=pub.source_revision,path='/services/'+pub.slug+'/'))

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
    from .models import PriceItem, ServicePriceLink
    kind=draft['service_type']; nsi_id=draft['nsi_id']
    if settings.CMS_REQUIRE_CLASSIFIED_SERVICES and kind not in ('medical','nonmedical'):
        raise CmsError('nsi_required','Укажите тип услуги и, для медицинской, запись НСИ.')
    if service.service_type and not kind:
        raise CmsError('nsi_required','Нельзя снять классификацию уже классифицированной услуги.')
    nsi=None
    if kind=='medical':
        # Historical links may remain while the editor fixes the draft.
        nsi=service.nsi if service.nsi_id==nsi_id and service.service_type==kind else selected_nsi(nsi_id)
        if not nsi: raise CmsError('nsi_required','Выберите медицинскую запись НСИ.')
        draft['official_title']=nsi.name[:500]
    elif nsi_id is not None:
        raise CmsError('nsi_required','НСИ используется только для медицинских услуг.')
    origin=draft['manual_price_origin']
    if origin:
        from .models import ServiceExcelSource
        from .service_excel_source import title_key
        source=ServiceExcelSource.objects.filter(pk=origin['source_id']).first()
        item=next((row for row in source.rows if row['ordinal']==origin['ordinal']),None) if source else None
        if not (nsi and item and not item['flags'] and item['amount'] is not None
                and normalize_code(item['code'])==normalize_code(nsi.code)
                and title_key(item['title'])==title_key(nsi.name)
                and str(draft['manual_price'])==str(item['amount'])):
            raise CmsError('price_source_mismatch','Цена не совпадает с выбранной строкой Excel и НСИ.')
    old_links={link['id']:link for link in service.price_links}
    resolved=[]; positions=set()
    for link in draft['price_links']:
        item=PriceItem.objects.select_related('nsi','revision').filter(pk=link['item_id'],revision_id=link['revision_id']).first()
        if not item: raise ValueError('Позиция не принадлежит выбранной редакции прейскуранта.')
        old_link=old_links.get(link['id'])
        unchanged=(old_link==link and service.service_type==kind and service.nsi_id==nsi_id)
        same_saved_item=bool(old_link and old_link['item_id']==link['item_id'] and old_link['revision_id']==link['revision_id'])
        candidate=item
        if same_saved_item and item.position_id:
            from .price_resolver import resolve_draft_item
            candidate=resolve_draft_item(link)
        if kind and not unchanged and (not candidate or not candidate.position_id or not price_is_current(candidate) or not same_classification(nsi,kind,candidate)):
            raise CmsError('price_classification','Выберите действующую цену, соответствующую типу и НСИ услуги.')
        if item.position_id:
            if item.position_id in positions:
                raise CmsError('price_duplicate','Одна постоянная ценовая позиция может быть связана только один раз.')
            positions.add(item.position_id)
            resolved.append((link,item.position_id))
    service.service_type=kind; service.nsi=nsi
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
    # R4 dual write: the old JSON is retained for existing readers until R5.
    # Rebuild only this service's links; publications are never changed here.
    service.relational_price_links.all().delete()
    for order,(link,position_id) in enumerate(resolved):
        row=ServicePriceLink.objects.create(service=service,position_id=position_id,order=order)
        row.variants.set(link['variant_ids'])


@transaction.atomic
def write(user,data,pk=None):
    require_editor(user)
    obj(data,{'operation_id','client_id','draft','source'} if pk is None else {'operation_id','expected_revision','changes'},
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
        raw=copy.deepcopy(data['draft']);obj(raw,FIELDS,['content'] if 'source' in data else ['title','content'])
        if 'source' in data: source_defaults(raw,data['source'])
        if 'service_type' in raw and raw['service_type'] not in ('medical','nonmedical'):
            raise CmsError('nsi_required','Укажите тип услуги.')
        if 'slug' not in raw:
            slug=slugify(text(raw['title'],300,True))[:160].strip('-') or 'service-'+str(client)[:8]
            if (Service.objects.filter(slug=slug).exists() or ServicePublication.objects.filter(slug=slug).exists()
                    or PagePublication.objects.filter(path='/services/'+slug+'/').exists()):
                slug=slug+'-'+str(client)
            raw['slug']=slug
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
        q=request.query_params.get('q','');text(q,200);q=q.strip()
        limit=request.query_params.get('limit','50'); offset=request.query_params.get('offset','0')
        if not limit.isascii() or not limit.isdecimal() or not 1<=int(limit)<=100 or not offset.isascii() or not offset.isdecimal() or int(offset)>1000000:
            raise ValueError('Некорректная страница.')
        active=Q(publication__is_active=True); current=Q(publication__source_revision=F('draft_revision'))
        filters={'':Q(),'draft':Q(publication__isnull=True),'published':active & current,
                 'changes':active & ~current,'unpublished':Q(publication__is_active=False)}
        state=request.query_params.get('publication_state','')
        kind=request.query_params.get('service_type','')
        conditions=request.query_params.get('conditions','')
        if state not in filters or kind not in ('','medical','nonmedical','legacy') or conditions not in ('','oms','paid','both','unknown'):
            raise ValueError('Неизвестный фильтр.')
        matches=Q(title__icontains=q)|Q(official_title__icontains=q)
        if q:
            matches|=Q(nsi__normalized_code__contains=normalize_code(q))|Q(search_aliases__icontains=q)
        qs=Service.objects.filter(matches & filters[state])
        if kind: qs=qs.filter(service_type__isnull=True) if kind=='legacy' else qs.filter(service_type=kind)
        if conditions: qs=qs.filter(conditions=conditions)
        for param,field in [('department_id','locations__department_id'),('category_id','categories__id')]:
            value=request.query_params.get(param)
            if value: qs=qs.filter(**{field:uuid_value(value,param)})
        qs=qs.distinct().select_related('publication','nsi').defer('content','publication__content').order_by('title','id')
        count,start=int(limit),int(offset);total=qs.count(); entries=list(qs[start:start+count])
        # Batch lookup, no per-service query or full price-list download.
        from .models import PriceItem
        ids=set()
        for row in entries:
            for link in row.price_links:
                try: ids.add(uuid_value(link['item_id'],'item_id'))
                except (KeyError,TypeError,CmsError): continue
        originals={str(item.pk):item for item in PriceItem.objects.filter(pk__in=ids)}
        current=current_price_items()
        positions={item.position_id for item in originals.values() if item.position_id}
        by_position={item.position_id:item for item in current.filter(position_id__in=positions)}
        legacy={str(item.pk):item for item in current.filter(pk__in=ids,position_id__isnull=True)}
        prices={key:(by_position.get(old.position_id) if old.position_id else legacy.get(key))
                for key,old in originals.items()}
        prices={key:item for key,item in prices.items() if item is not None}
        items=[]
        for row in entries:
            pub=getattr(row,'publication',None)
            status='draft' if pub is None else 'unpublished' if not pub.is_active else 'changes' if pub.source_revision!=row.draft_revision else 'published'
            valid=[prices[link.get('item_id')].amount for link in row.price_links
                   if isinstance(link,dict) and isinstance(link.get('item_id'),str) and link.get('item_id') in prices
                   and str(originals[link['item_id']].revision_id)==link.get('revision_id') and (not row.service_type or same_classification(row.nsi,row.service_type,prices[link['item_id']]))]
            available=bool(valid) and len(valid)==len(row.price_links)
            if row.manual_price is not None:
                summary=dict(status='available',min=format(row.manual_price,'.2f'),max=format(row.manual_price,'.2f'),count=1,currency='RUB')
            else:
                summary=dict(status='available' if available else 'oms' if row.conditions=='oms' else 'missing',
                    min=format(min(valid),'.2f') if available else None,max=format(max(valid),'.2f') if available else None,count=len(valid) if available else 0,currency='RUB')
            codes={prices[link['item_id']].code for link in row.price_links if isinstance(link,dict) and isinstance(link.get('item_id'),str) and link['item_id'] in prices and prices[link['item_id']].code}
            code=row.nsi.code if row.nsi_id else next(iter(codes)) if len(codes)==1 else ''
            items.append(dict(id=str(row.pk),title=row.title,slug=row.slug,draft_revision=row.draft_revision,
                state='draft',publication_state=status,code=code,
                service_type=row.service_type,conditions=row.conditions,price_summary=summary))
        next_offset=start+count if start+count<total else None
        return Response(dict(items=items,total=total,next_offset=next_offset,has_more=next_offset is not None))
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

    @transaction.atomic
    def delete(self,request,pk):
        require_editor(request.user);data=payload(request)
        obj(data,{'operation_id','expected_revision'},['operation_id','expected_revision'])
        operation=uuid_value(data['operation_id'],'operation_id')
        _,user=lock_site(request.user);require_editor(user)
        key,digest,old=replay(user,'DELETE','/api/cms/services/'+str(pk)+'/',operation,data)
        if old is not None:return Response(old)
        row=Service.objects.select_for_update().filter(pk=pk).first()
        if row is None:raise CmsError('service_not_found','Услуга не найдена.',404)
        if type(data['expected_revision']) is not int or data['expected_revision']!=row.draft_revision:
            raise CmsError('revision_conflict','Услугу изменил другой сотрудник.',409)
        if ServicePublication.objects.filter(service=row).exists():
            raise CmsError('service_has_publication','Услуга имеет историю публикации. Используйте снятие с сайта.',409)
        row.delete()
        result={'id':str(pk),'deleted':True}
        complete(key,digest,result,200)
        return Response(result)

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

class ServicePriceOptions(ServiceBase):
    def get(self,request):
        require_editor(request.user)
        from .models import PriceItem
        q=request.query_params.get('q','').strip(); text(q,200)
        raw_ids=request.query_params.get('ids','')
        if raw_ids:
            values=raw_ids.split(',')
            if len(values)>100: raise ValueError('Слишком много позиций.')
            qs=PriceItem.objects.filter(pk__in=[uuid_value(x,'item_id') for x in values])
            originals=list(qs.select_related('revision','nsi'))
            from .price_resolver import effective_revision
            revision=effective_revision()
            by_position={item.position_id:item for item in PriceItem.objects.filter(
                revision=revision,position_id__in=[x.position_id for x in originals if x.position_id]
            ).select_related('revision','nsi')} if revision else {}
            results=[]
            for old in originals:
                current=by_position.get(old.position_id) if old.position_id else None
                if current is None and revision and old.revision_id==revision.pk: current=old
                value=price_option(current or old,current=bool(current))
                value.update(id=str(old.pk),revision_id=str(old.revision_id),
                             resolved_item_id=str(current.pk) if current else None)
                results.append(value)
            return Response({'items':results,'next_offset':None})
        kind=request.query_params.get('service_type','')
        if kind not in ('','medical','nonmedical'): raise ValueError('Неизвестный тип.')
        qs=current_price_items().filter(position__isnull=False,service_type__in=['medical','nonmedical'])
        from nsi.repository import active_dictionary
        from nsi.models import NsiVersionMatch
        dictionary=active_dictionary()
        if dictionary and dictionary.active_version_id:
            active_id=dictionary.active_version_id
            valid_rows=NsiMedicalService.objects.filter(version_id=active_id,is_active=True).exclude(normalized_code='')
            mapped=NsiVersionMatch.objects.filter(target_version_id=active_id,new_record_id__in=valid_rows.values('pk'),state__in=['exact','approved']).values('old_record_id')
            qs=qs.filter(Q(service_type='nonmedical')|Q(service_type='medical',nsi_id__in=valid_rows.values('pk'))|Q(service_type='medical',nsi_id__in=mapped))
        else:
            qs=qs.filter(service_type='nonmedical')
        if kind: qs=qs.filter(service_type=kind)
        if q: qs=qs.filter(Q(title__icontains=q)|Q(code__icontains=q)|Q(nsi__normalized_code__contains=normalize_code(q)))
        # Restrict by approved current mapping for the chosen medical record.
        nsi_pk=request.query_params.get('nsi_id')
        if nsi_pk:
            if not nsi_pk.isascii() or not nsi_pk.isdecimal() or len(nsi_pk)>18: raise ValueError('Некорректный ID НСИ.')
            row=NsiMedicalService.objects.filter(pk=int(nsi_pk)).first()
            current=resolve_current(row) if row else None
            if current:
                from nsi.models import NsiVersionMatch
                matching=NsiVersionMatch.objects.filter(new_record=current,target_version_id=current.version_id,state__in=['exact','approved']).values('old_record_id')
                qs=qs.filter(service_type='medical').filter(Q(nsi=current)|Q(nsi_id__in=matching))
            else: qs=qs.none()
        limit=request.query_params.get('limit','20');offset=request.query_params.get('offset','0')
        if not limit.isascii() or not limit.isdecimal() or not 1<=int(limit)<=50 or not offset.isascii() or not offset.isdecimal() or int(offset)>1000000:
            raise ValueError('Некорректная страница.')
        start,count=int(offset),int(limit)
        rows=list(qs.select_related('revision','nsi').order_by('title','id')[start:start+count+1])
        return Response({'items':[price_option(x,current=True) for x in rows[:count]],'next_offset':start+count if len(rows)>count else None})
