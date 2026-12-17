"""Prepare additive draft changes; this file is executed by Django shell."""
import copy, json, hashlib, csv, re, os
from pathlib import Path
from urllib.parse import urlsplit
from django.db import transaction
from pages.models import Page, PagePublication
from pages.page_document import normalize_document

base=Path('/tmp/aokb-transfer')
sources=json.loads((base/'sources.json').read_text(encoding='utf-8'))
rows=[]
def ident(value):return 'transfer-'+hashlib.sha256(value.encode()).hexdigest()[:20]
def block(kind,key,data,children=None):
    b=dict(id=ident(key),type=kind,name=data.get('title',kind),data=data,style={},responsive={})
    if children is not None:b['children']=children
    return b
def source_content(row):
    result=[]
    text=row.get('text','').strip()
    from pages.transfer_content import separate_price_fragments
    text, price_fragments = separate_price_fragments(text)
    if price_fragments:
        rows.append(dict(source=row['url'],target='',status='price_fragments_require_review',title=row.get('title','')))
        review_file = base/'price-fragments-review.json'
        previous = json.loads(review_file.read_text(encoding='utf-8')) if review_file.exists() else []
        previous.append({'source': row['url'], 'fragments': price_fragments})
        review_file.write_text(json.dumps(previous,ensure_ascii=False,indent=2),encoding='utf-8')
    if text:
        # Plain text, never raw source HTML. Preserve all extracted text in chunks.
        for offset in range(0,len(text),20000):result.append(block('text',row['url']+f'#text{offset}',dict(title='',description=text[offset:offset+20000])))
    docs=[]
    for link in row.get('links',[]):
        if link['url'].startswith(('https://','http://')) and link['url']!=row['url']:
            if not any(d['url']==link['url'] for d in docs):docs.append(dict(title=link['title'][:300],url=link['url']))
    for offset in range(0,len(docs),100):result.append(block('documents',row['url']+f'#docs{offset}',dict(title='Документы и связанные материалы',items=docs[offset:offset+100])))
    for image in list({i['url']:i for i in row.get('images',[])}.values()):
        if '/upload/' in image['url']:
            result.append(block('image',row['url']+'#'+image['url'],dict(src=image['url'],alt=image['alt'][:1000])))
    return result
def record(row,kind):
    return block(kind,row['url'],dict(title=(row.get('label') or row.get('title') or row['url'])[:300]),source_content(row))
def norm(s):return re.sub(r'[^а-яa-z0-9]','',s.lower().replace('ё','е'))
def tabkey(key):return 'tab_'+'-'.join(format(ord(c),'x') for c in key)
available=[r for r in sources if r['status']=='extracted_pending_review']
centers=[r for r in available if urlsplit(r['url']).path.startswith('/hospital/centers/') and len(urlsplit(r['url']).path.strip('/').split('/'))==3]
departments=[r for r in available if urlsplit(r['url']).path.startswith(('/hospital/stationar/','/hospital/regional/','/hospital/str-podr/'))]

with transaction.atomic():
    pages={p.slug:p for p in Page.objects.select_for_update().filter(pk__in=[10,11])}
    assert set(pages)=={'centers','services'}
    assert pages['centers'].draft_revision==8 and pages['services'].draft_revision==3,'Draft changed; re-review before importing'
    before=list(PagePublication.objects.order_by('pk').values())
    backup=[dict(id=p.pk,revision=p.draft_revision,content=p.content) for p in pages.values()]
    (base/'drafts-before.json').write_text(json.dumps(backup,ensure_ascii=False),encoding='utf-8')
    p=pages['centers'];doc=copy.deepcopy(p.content)
    catalog=next(b for b in doc['blocks'] if b['type']=='catalog')
    for row in centers:
        name=row.get('title') or row['label']
        current=next((x for x in catalog.get('children',[]) if norm(x.get('data',{}).get('title',x.get('name','')))==norm(name)),None)
        existing=current is not None
        if current is None:
            current=record(row,'catalogEntry');catalog.setdefault('children',[]).append(current)
        rows.append(dict(source=row['url'],target='/centers/?catalog-'+catalog['id']+'='+current['id'],status='existing_manual_preserved' if existing else 'draft_pending_review',title=name))
        for child in available:
            if child['url']!=row['url'] and child['url'].startswith(row['url']):
                title=child.get('title') or child.get('label')
                old=next((x for x in current.get('children',[]) if x['type']=='catalogDetail' and norm(x.get('data',{}).get('title',x.get('name','')))==norm(title)),None)
                if old is None:
                    old=record(child,'catalogDetail');current.setdefault('children',[]).append(old)
                rows.append(dict(source=child['url'],target='/centers/?catalog-'+catalog['id']+'='+current['id']+'&catalog-'+catalog['id']+'-tab=items&catalog-'+catalog['id']+'-detail='+old['id'],status='draft_pending_review',title=title))
    p.content=normalize_document(doc);p.draft_revision+=1;p.save(update_fields=['content','draft_revision','updated_at'])
    p=pages['services'];doc=copy.deepcopy(p.content)
    entries=[]
    # Each source branch retains its own entry; descendants are shown within it.
    branch_roots=[r for r in departments if len(urlsplit(r['url']).path.strip('/').split('/'))==2 or urlsplit(r['url']).path.endswith(('/therapeutic_departments/','/surgical_departments/','/diagnostic_departments/','/prochie_struct/'))]
    assigned=set()
    for root in sorted(branch_roots,key=lambda r:-len(r['url'])):
        entry=record(root,'catalogEntry')
        rows.append(dict(source=root['url'],target='/services/?'+tabkey(ident('services-tabs'))+'='+ident('units-section')+'&catalog-'+ident('units-catalog')+'='+entry['id'],status='draft_pending_review',title=root.get('title') or root.get('label')))
        for row in departments:
            if row['url']!=root['url'] and row['url'].startswith(root['url']) and row['url'] not in assigned and row not in branch_roots:
                detail=record(row,'catalogDetail');entry['children'].append(detail);assigned.add(row['url'])
                rows.append(dict(source=row['url'],target='/services/?'+tabkey(ident('services-tabs'))+'='+ident('units-section')+'&catalog-'+ident('units-catalog')+'='+entry['id']+'&catalog-'+ident('units-catalog')+'-detail='+detail['id'],status='draft_pending_review',title=row.get('title') or row.get('label')))
        entries.append(entry);assigned.add(root['url'])
    for row in departments:
        if row['url'] not in assigned:
            entry=record(row,'catalogEntry');entries.append(entry)
            rows.append(dict(source=row['url'],target='/services/?'+tabkey(ident('services-tabs'))+'='+ident('units-section')+'&catalog-'+ident('units-catalog')+'='+entry['id'],status='draft_pending_review',title=row.get('title') or row.get('label')))
    unit_catalog=block('catalog','units-catalog',dict(title='Подразделения',preset='departments',source='inline',formatVersion=1,searchable=True,descriptionLabel='Информация',collectionLabel='Отделения'),entries)
    service_rows=json.loads((base/'patient-service-list.json').read_text(encoding='utf-8'))
    assert len(service_rows)<=2000,'Service list exceeds validated limit'
    service_list=block('infoTiles','services-list',dict(title='Найти услугу',displayMode='list',searchable=True,filterable=True,items=service_rows))
    tabs=block('tabs','services-tabs',{},[
        block('section','list-section',dict(title='Услуги'),[
            service_list,
            block('button','service-reception',dict(text='Порядок обращения в поликлинику',url='https://aokb28.su/hospital-patient/reception-and-treatment/poryadok-napravleniya-patsienta-na-konsultatsiyu-v-okdp-gauz-ao-amurskaya-oblastnaya-klinicheskaya-b/')),
            block('button','service-preparation',dict(text='Подготовка к исследованиям',url='https://aokb28.su/hospital-patient/useful-information/podgotovka-k-diagnosticheskim-issledovaniyam-/')),
        ]),
        block('section','units-section',dict(title='Подразделения'),[unit_catalog]),
    ])
    for old in doc['blocks']:
        if old['type']=='serviceCatalog':old['hidden']=True # Kept in draft, publication unchanged.
    doc['blocks'].insert(1,tabs)
    p.content=normalize_document(doc);p.draft_revision+=1;p.save(update_fields=['content','draft_revision','updated_at'])
    assert list(PagePublication.objects.order_by('pk').values())==before,'Publications changed'
    covered={r['source'] for r in rows}
    for row in sources:
        if row['url'] not in covered:rows.append(dict(source=row['url'],target='',status=row['status'] if row['status']!='extracted_pending_review' else 'source_collected_pending_mapping',title=row.get('title') or row.get('label','')))
    with (base/'transfer_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['source','target','status','title']);writer.writeheader();writer.writerows(rows)
    with (base/'services_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['title','group','source','status']);writer.writeheader()
        writer.writerows(dict(title=r['title'],group=r['category'],source=r['actionUrl'],status='name_transferred_no_prices_instruction_pending_review') for r in service_rows)
    print(json.dumps(dict(centers=len(centers),department_entries=len(entries),services=len(service_rows),manifest_rows=len(rows),publications_unchanged=True,manual_content_preserved=True)))
    if os.environ.get('AOKB_TRANSFER_APPLY')!='1':
        transaction.set_rollback(True)
        print('DRY RUN: database changes rolled back')
