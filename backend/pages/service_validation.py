"""Bounded draft validation; this module never fetches source URLs."""
import copy
import re
import uuid
from datetime import datetime
from .page_document import normalize_document

FIELDS={'title','slug','official_title','summary','manual_price','manual_price_origin','search_aliases','category_ids','content','conditions','referral_required','age_note','required_documents','sources','review_note','variants','locations','instructions','price_links','service_type','nsi_id'}
def ident(value):
    if not isinstance(value,str): raise ValueError('Ожидается UUID.')
    return str(uuid.UUID(value))
def text(value,limit,required=False):
    if not isinstance(value,str) or len(value)>limit or required and not value.strip():raise ValueError('Некорректное текстовое поле.')
    return value
def rows(value,limit):
    if not isinstance(value,list) or len(value)>limit:raise ValueError('Слишком большой или некорректный список.')
    return value
def obj(value,allowed,required=()):
    if not isinstance(value,dict) or set(value)-set(allowed) or not set(required)<=set(value):raise ValueError('Недопустимые поля.')
    return value
def ids(value,limit):
    result=[ident(x) for x in rows(value,limit)]
    if len(set(result))!=len(result):raise ValueError('Повторяющиеся идентификаторы.')
    return result
def sources(value,limit=20):
    result=copy.deepcopy(rows(value,limit))
    for row in result:
        obj(row,{'url','note','checked_at'},['url'])
        url=text(row['url'],2048)
        if not re.fullmatch(r'https://(?:www\.)?aokb28\.su/[^\s\\]*',url):raise ValueError('Источник должен находиться на официальном HTTPS-сайте.')
        if 'note' in row:text(row['note'],500)
        if row.get('checked_at') is not None:
            parsed=datetime.fromisoformat(text(row['checked_at'],50).replace('Z','+00:00'))
            if parsed.tzinfo is None:raise ValueError('Укажите часовой пояс даты проверки.')
    return result

def normalize_service(value):
    obj(value,FIELDS,['title','slug','content'])
    result=copy.deepcopy(value)
    kind=value.get('service_type'); nsi=value.get('nsi_id')
    if kind not in (None,'medical','nonmedical') or (kind=='medical' and (type(nsi) is not int or not 1<=nsi<=9223372036854775807)) or (kind!='medical' and nsi is not None):
        raise ValueError('Некорректная связь с НСИ.')
    result.update(service_type=kind,nsi_id=nsi)
    for key,limit in [('title',300),('official_title',500),('summary',1000),('age_note',500),('required_documents',2000),('review_note',1000)]:
        result[key]=text(value.get(key,''),limit,key=='title')
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',text(value['slug'],200)):raise ValueError('Некорректный адрес услуги.')
    result['slug']=value['slug']
    manual_price=value.get('manual_price')
    if manual_price in ('',None):result['manual_price']=None
    else:
        from decimal import Decimal, InvalidOperation
        try:amount=Decimal(str(manual_price))
        except (InvalidOperation,TypeError,ValueError):raise ValueError('Укажите корректную цену.')
        if not amount.is_finite() or amount<0 or amount>=Decimal('10000000000') or amount.as_tuple().exponent < -2:
            raise ValueError('Укажите корректную цену.')
        result['manual_price']=amount
    if result['manual_price'] is not None and value.get('price_links'):
        raise ValueError('Выберите один источник цены: вручную или из прейскуранта.')
    origin=value.get('manual_price_origin')
    if origin is not None:
        obj(origin,{'source_id','ordinal'},['source_id','ordinal'])
        if result['manual_price'] is None or type(origin['ordinal']) is not int or origin['ordinal']<1:
            raise ValueError('Некорректная ссылка на строку Excel.')
        result['manual_price_origin']={'source_id':ident(origin['source_id']),'ordinal':origin['ordinal']}
    else:result['manual_price_origin']=None
    if result.get('conditions','unknown') not in ('unknown','oms','paid','both'):raise ValueError('Некорректные условия получения.')
    result.setdefault('conditions','unknown')
    referral=value.get('referral_required')
    if referral is not None and type(referral) is not bool:raise ValueError('Некорректное значение направления.')
    result['referral_required']=referral
    result['search_aliases']=[text(x,200) for x in rows(value.get('search_aliases',[]),30)]
    result['category_ids']=ids(value.get('category_ids',[]),10)
    if not isinstance(value['content'],dict) or type(value['content'].get('schemaVersion')) is not int or value['content']['schemaVersion']!=2:raise ValueError('Нужен документ версии 2.')
    result['content']=normalize_document(value['content'])
    result['sources']=sources(value.get('sources',[]))
    variants=[]
    for row in rows(value.get('variants',[]),20):
        obj(row,{'id','title','summary'},['id','title'])
        variants.append({'id':ident(row['id']),'title':text(row['title'],300,True),'summary':text(row.get('summary',''),1000)})
    variant_ids=ids([x['id'] for x in variants],20);result['variants']=variants
    links=[]
    for row in rows(value.get('price_links',[]),100):
        obj(row,{'id','revision_id','item_id','variant_ids'},['id','revision_id','item_id','variant_ids'])
        link={'id':ident(row['id']),'revision_id':ident(row['revision_id']),'item_id':ident(row['item_id']),'variant_ids':ids(row['variant_ids'],20)}
        if set(link['variant_ids'])-set(variant_ids):raise ValueError('Вариант цены не принадлежит этой услуге.')
        links.append(link)
    ids([link['id'] for link in links],100);result['price_links']=links
    instructions=[]
    for row in rows(value.get('instructions',[]),20):
        obj(row,{'id','title','url','summary','variant_ids','checked_at'},['id','title','url','variant_ids'])
        checked=sources([{'url':row['url'],'checked_at':row.get('checked_at')}])[0]
        item={'id':ident(row['id']),'title':text(row['title'],300,True),
              'url':checked['url'],'summary':text(row.get('summary',''),10000),
              'variant_ids':ids(row['variant_ids'],20),'checked_at':checked.get('checked_at')}
        if set(item['variant_ids'])-set(variant_ids):raise ValueError('Вариант инструкции не принадлежит этой услуге.')
        instructions.append(item)
    ids([row['id'] for row in instructions],20)
    result['instructions']=instructions
    locations=[]
    for row in rows(value.get('locations',[]),20):
        obj(row,{'id','department_id','unit_label','address','room','appointment_hours','opening_hours','variant_ids','contact_ref','sources'},['id','department_id','unit_label','variant_ids','contact_ref'])
        item={'id':ident(row['id']),'department_id':ident(row['department_id']) if row['department_id'] is not None else None,
              'variant_ids':ids(row['variant_ids'],20),'sources':sources(row.get('sources',[]),10),'contact_ref':copy.deepcopy(row['contact_ref'])}
        if set(item['variant_ids'])-set(variant_ids):raise ValueError('Вариант места не принадлежит этой услуге.')
        for key,limit in [('unit_label',300),('address',500),('room',100),('appointment_hours',500),('opening_hours',500)]:item[key]=text(row.get(key,''),limit)
        if not item['department_id'] and not item['unit_label'].strip():raise ValueError('Выберите подразделение или укажите место.')
        contact=item['contact_ref']
        if contact is not None:
            obj(contact,{'page_path','publication_version','block_id','entry_id'},['page_path','publication_version','block_id','entry_id'])
            if contact['page_path']!='/contacts/' or type(contact['publication_version']) is not int or contact['publication_version']<1:raise ValueError('Некорректная ссылка на контакт.')
            text(contact['block_id'],100,True)
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',text(contact['entry_id'],100)):raise ValueError('Некорректная запись контакта.')
        locations.append(item)
    ids([x['id'] for x in locations],20);result['locations']=locations
    return result
