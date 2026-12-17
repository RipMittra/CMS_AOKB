"""Read-only service checks and page preview. Never publishes or modifies drafts."""
import copy
import hashlib
import json
from django.conf import settings
from .models import Service, PagePublication, MedicalDepartment, ServicePublication
from .services_api import ServiceBase, represent
from .medical_units_api import require_editor
from .cms_service import CmsError
from .page_document import normalize_document
from .block_validation import CATALOG_CONTENT_TYPES
from .contact_directory import contact_public_content

def visible_contacts(publication):
    result=[]
    if publication is None:return result
    def walk(blocks):
        for block in blocks:
            if block.get('hidden') or block['type']=='catalog':continue
            if block['type']=='contactDirectory':
                data=block.get('data',{})
                source_id=data.get('sourceBlockId') if data.get('contactMode')=='selected' and not data.get('siteContacts') else None
                for entry in data.get('entries',[]):
                    if entry.get('id') and entry.get('name','').strip():
                        result.append({'label':entry['name'],'address':entry.get('address',''),
                            'reference':{'page_path':'/contacts/','publication_version':publication.publication_version,'block_id':source_id or block['id'],'entry_id':entry['id']}})
            walk(block.get('children',[]))
    walk(contact_public_content(publication)['blocks']);return result

def assess(service):
    draft=represent(service)['draft'];checks=[];warnings=[]
    def check(code,ok,message):
        checks.append({'code':code,'ok':bool(ok),'message':message})
    if settings.CMS_REQUIRE_CLASSIFIED_SERVICES:
        check('classification',service.service_type in ('medical','nonmedical'),'Укажите тип услуги.')
    if service.service_type:
        from nsi.repository import resolve_current
        from nsi.services.parser import normalize_code
        from .services_api import same_classification
        current_nsi=resolve_current(service.nsi) if service.nsi_id else None
        check('nsi',service.service_type=='nonmedical' or (current_nsi and
              normalize_code(current_nsi.code)==normalize_code(service.nsi.code)),
              'Выберите действующее соответствие НСИ.')
        check('conditions',draft['conditions']!='unknown','Укажите условия оказания услуги.')
        check('locations',draft['locations'],'Укажите место оказания услуги.')
        if draft['conditions'] in ('paid','both'):
            check('prices',draft['price_links'],'Выберите действующую цену из прейскуранта.')
    check('summary',draft['summary'].strip(),'Добавьте краткое описание услуги.')
    check('category',draft['category_ids'],'Выберите хотя бы один раздел каталога.')
    def walk(nodes):
        for node in nodes:
            if node.get('hidden'):continue
            yield node
            yield from walk(node.get('children',[]))
    description=list(walk(draft['content']['blocks']))
    check('description_blocks',all(node['type'] in CATALOG_CONTENT_TYPES for node in description),'В описании есть блоки, не предназначенные для страницы услуги. Они сохранены в черновике, но исключены из предпросмотра.')
    check('heading',not any(node['type']=='heading' and node['data'].get('level')=='h1' for node in description),'Используйте в описании подзаголовки: главный заголовок формируется из названия услуги.')
    check('sources',any(row.get('checked_at') for row in draft['sources']),'Укажите источник и явно отметьте его проверку.')
    pub=PagePublication.objects.filter(path='/contacts/',is_active=True).first()
    contacts=visible_contacts(pub)
    for index,place in enumerate(draft['locations'],1):
        if place['contact_ref'] is not None:
            check('contact_'+str(index),any(row['reference']==place['contact_ref'] for row in contacts),f'Выберите актуальный опубликованный контакт для места {index}.')
        if place['department_id']:
            department=MedicalDepartment.objects.filter(pk=place['department_id']).first()
            check('department_'+str(index),department and department.published_revision>0,f'Подразделение места {index} должно иметь опубликованную версию.')
    check('path',not PagePublication.objects.filter(path='/services/'+service.slug+'/',is_active=True).exists(),'Адрес услуги занят страницей CMS.')
    check('service_path',not ServicePublication.objects.filter(slug=service.slug).exclude(service=service).exists(),'Адрес закреплён за другой услугой.')
    from .price_resolver import resolve_draft_item
    valid_prices=[]
    if draft['price_links']:
        check('price_conditions',draft['conditions'] in ('paid','both'),'Согласуйте выбранные цены с условиями получения услуги.')
    for index,link in enumerate(draft['price_links'],1):
        item=resolve_draft_item(link)
        valid=item is not None
        if valid and service.service_type:
            from types import SimpleNamespace
            from .price_resolver import public_item_matches
            frozen=SimpleNamespace(service_type=service.service_type,published_nsi_id=service.nsi_id,
                published_nsi=service.nsi,published_code=service.nsi.code if service.nsi_id else '')
            valid=bool(item.position_id and same_classification(service.nsi,service.service_type,item)
                       and public_item_matches(frozen,item))
        if valid and item.revision.document_sha256 and not service.service_type:
            valid=False
        check('price_'+str(index),valid,f'Проверьте цену {index}: нужна подтверждённая редакция с действующим периодом.')
        if valid:valid_prices.append((link,item))
    if draft['price_links'] and draft['conditions'] in ('paid','both'):
        if draft['variants']:
            covered={variant for link,item in valid_prices for variant in (link['variant_ids'] or [v['id'] for v in draft['variants']])}
            check('price_coverage',all(v['id'] in covered for v in draft['variants']),'Уточните стоимость каждого варианта услуги.')
    for index,instruction in enumerate(draft['instructions'],1):
        check('instruction_'+str(index),instruction.get('checked_at'),f'Подтвердите проверку инструкции {index} и её применимости.')
    if draft['variants'] and draft['instructions']:
        covered={variant for instruction in draft['instructions'] for variant in (instruction['variant_ids'] or [v['id'] for v in draft['variants']])}
        check('instruction_coverage',all(v['id'] in covered for v in draft['variants']),'Уточните подготовку для каждого варианта услуги.')
    warnings.append('Проверка заполнения не подтверждает медицинскую достоверность инструкций.')
    if draft['variants']:warnings.append('Проверьте различия условий, подготовки и стоимости каждого варианта исследования.')
    # Preview is explicitly private; it is not exposed by the public resolver.
    blocks=[];price_validity={}; frozen_price_links=[]
    def add(kind,data):blocks.append({'id':'service-preview-'+str(len(blocks)+1),'type':kind,'data':data,'style':{},'responsive':{}})
    add('heading',{'text':draft['title'],'level':'h1'})
    if draft['summary'].strip():add('text',{'title':'Об услуге','description':draft['summary']})
    def preview_nodes(nodes):
        result=[]
        for node in copy.deepcopy(nodes):
            if node['type'] not in CATALOG_CONTENT_TYPES:continue
            node['id']='description-'+node['id']
            if node['type']=='heading' and node['data'].get('level')=='h1':node['data']['level']='h2'
            if 'children' in node:node['children']=preview_nodes(node['children'])
            result.append(node)
        return result
    blocks.extend(preview_nodes(draft['content']['blocks']))
    labels={'oms':'По ОМС','paid':'Платно','both':'По ОМС и платно'}
    if draft['conditions'] in labels:add('text',{'title':'Условия получения','description':labels[draft['conditions']]})
    if draft['referral_required'] is not None:add('text',{'title':'Направление врача','description':'Требуется' if draft['referral_required'] else 'Не требуется'})
    if draft['required_documents'].strip():add('text',{'title':'Необходимые документы','description':draft['required_documents']})
    if draft['age_note'].strip():add('text',{'title':'Возраст и ограничения','description':draft['age_note']})
    if draft['variants']:add('list',{'title':'Варианты услуги','listType':'bullet','items':[r['title']+(' — '+r['summary'] if r['summary'] else '') for r in draft['variants']]})
    for link,item in (valid_prices if draft['conditions'] in ('paid','both') else []):
        first=len(blocks)
        applies=[v['title'] for v in draft['variants'] if v['id'] in link['variant_ids']]
        amount = f'{item.amount:.2f} ₽' + (f' / {item.unit}' if item.unit else '')
        add('text',{'title':item.title,'description':amount+'. '+('Для вариантов: '+', '.join(applies) if applies else 'Для всей услуги')+f'. Прейскурант: {item.revision.title}.'})
        from .price_resolver import document_url
        url=document_url(item.revision) or item.revision.source_url
        add('button',{'text':'Источник стоимости','url':url})
        if item.position_id:
            frozen_price_links.append(dict(position_id=str(item.position_id),variant_ids=link['variant_ids'],
                variant_labels=applies,slot=blocks[first]['id']))
        for node in blocks[first:]:price_validity[node['id']]={'from':item.revision.valid_from.isoformat(),'until':item.revision.valid_until.isoformat() if item.revision.valid_until else None}
    for instruction in draft['instructions']:
        if not instruction.get('checked_at'):continue
        applies=[v['title'] for v in draft['variants'] if v['id'] in instruction['variant_ids']]
        add('text',{'title':instruction['title'],'description':'\n'.join(filter(None,[instruction['summary'],('Для вариантов: '+', '.join(applies)) if applies else 'Для всей услуги']))})
        add('button',{'text':'Открыть источник подготовки','url':instruction['url']})
    locations = []
    for index,place in enumerate(draft['locations'],1):
        department=MedicalDepartment.objects.filter(pk=place['department_id'],published_revision__gt=0).first() if place['department_id'] else None
        department_title=department.published_snapshot.get('title','') if department else ''
        department_hours=department.published_snapshot.get('hours','') if department and not place['room'] else ''
        variants=[r['title'] for r in draft['variants'] if r['id'] in place['variant_ids']]
        hours = ''
        if place['opening_hours']:
            label = 'Время работы кабинета' if place['room'] else 'Время работы места оказания'
            hours = f"{label}: {place['opening_hours']}"
        elif department_hours:
            hours = f'Часы работы отделения: {department_hours}'
        title = department_title or place['unit_label']
        if title:
            identity = (str(department.pk) if department else '', title.casefold(), place['address'].casefold())
            key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:32]
            locations.append({
                'id': key, 'title': title, 'address': place['address'],
                'hours': department.published_snapshot.get('hours', '') if department else '',
            })
        summary='\n'.join(filter(None,[place['address'],('Кабинет: '+place['room']) if place['room'] else '',hours,('График записи: '+place['appointment_hours']) if place['appointment_hours'] else '',('Для вариантов: '+', '.join(variants)) if variants else '']))
        add('text',{'title':place['unit_label'] or department_title or 'Место оказания '+str(index),'description':summary})
        contact=next((c for c in contacts if c['reference']==place['contact_ref']),None)
        if contact:
            from .contact_link_helpers import contact_fragment
            ref=contact['reference'];add('button',{'text':'Контакты для записи: '+contact['label'],'url':'/contacts/#'+contact_fragment(ref['block_id'],ref['entry_id'])})
    document=normalize_document({'schemaVersion':2,'blocks':blocks})
    categories=list(service.categories.order_by('id').values('id','title','order'))
    digest=hashlib.sha256(json.dumps({'draft':draft,'contacts':contacts,'checks':checks,'preview':document,'price_validity':price_validity,'frozen_price_links':frozen_price_links,'categories':categories,'locations':locations},sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()
    return {'service_id':str(service.pk),'draft_revision':service.draft_revision,'checks_passed':all(row['ok'] for row in checks),
            'checks':checks,'warnings':warnings,'review_fingerprint':digest,'publication_enabled':all(row['ok'] for row in checks),'preview':document,'price_validity':price_validity,'locations':locations,'frozen_price_links':frozen_price_links}

class ServiceReadiness(ServiceBase):
    def get(self,request,pk):
        require_editor(request.user)
        row=Service.objects.filter(pk=pk).first()
        if row is None:raise CmsError('service_not_found','Услуга не найдена.',404)
        from rest_framework.response import Response
        return Response(assess(row))

class ServiceLinkOptions(ServiceBase):
    def get(self,request):
        require_editor(request.user)
        contacts=visible_contacts(PagePublication.objects.filter(path='/contacts/',is_active=True).first())
        departments=[{'id':str(row.id),'title':row.published_snapshot.get('title','Подразделение')} for row in MedicalDepartment.objects.filter(published_revision__gt=0)[:200]]
        from rest_framework.response import Response
        return Response({'contacts':contacts,'departments':departments})
