import json,copy,hashlib,csv,os
from pathlib import Path
from django.db import transaction
from pages.models import Page,PagePublication
from pages.page_document import normalize_document
from pages.transfer_content import separate_price_fragments
base=Path('/tmp/aokb-transfer')
sources=json.loads((base/'sources.json').read_text(encoding='utf-8'))
patient=json.loads((base/'patient-service-list.json').read_text(encoding='utf-8'))
manifest=list(csv.DictReader((base/'transfer_manifest.csv').open(encoding='utf-8-sig')))
dest={r['source']:r['target'] for r in manifest if r.get('target')}
def ident(value):return 'transfer-'+hashlib.sha256(value.encode()).hexdigest()[:20]
source_buttons={ident(r['url']+'#source') for r in sources}
removed=0;rewritten=0
def walk(nodes):
 global removed,rewritten
 out=[]
 for b in nodes:
  if b['id'] in source_buttons:
   assert b['type']=='button' and b['data']['text']=='Материал на сайте АОКБ','Imported button was changed manually'
   removed+=1;continue
  if b['type']=='documents' and b['id'].startswith('transfer-'):
   items=[]
   for item in b['data'].get('items',[]):
    if item['title'].strip().lower() in ('возврат к списку','вернуться к списку'):continue
    target=dest.get(item['url'])
    if target and target.startswith('/'):
     item['url']=target;rewritten+=1
    items.append(item)
   b['data']['items']=items
  if 'children' in b:b['children']=walk(b['children'])
  if b['type']=='infoTiles' and b['id']==ident('services-list'):
   assert len(b['data']['items'])==1328,'Patient list changed; do not overwrite'
   b['data']['items']=patient
  out.append(b)
 return out
with transaction.atomic():
 pages=list(Page.objects.select_for_update().filter(pk__in=[10,11]).order_by('pk'))
 assert {p.pk:p.draft_revision for p in pages}=={10:9,11:5},'Draft revisions changed'
 before=list(PagePublication.objects.order_by('pk').values())
 (base/'drafts-before-review.json').write_text(json.dumps([dict(id=p.pk,revision=p.draft_revision,content=p.content) for p in pages],ensure_ascii=False),encoding='utf-8')
 for p in pages:
  doc=copy.deepcopy(p.content);doc['blocks']=walk(doc['blocks'])
  p.content=normalize_document(doc);p.draft_revision+=1;p.save(update_fields=['content','draft_revision','updated_at'])
 assert list(PagePublication.objects.order_by('pk').values())==before
 # Regression: preserve text surrounding a price and retain the price separately.
 text,prices=separate_price_fragments('Описание отделения. Приём 1 900 руб. Запись по телефону. Подготовка обязательна.')
 assert 'Описание отделения.' in text and 'Запись по телефону.' in text and 'Подготовка обязательна.' in text
 assert prices==['1 900 руб.'] and '1 900' not in text
 assert separate_price_fragments('Рубрика: порядок обращения.')[0]=='Рубрика: порядок обращения.'
 print(json.dumps(dict(patient_entries=len(patient),source_buttons_removed=removed,internal_links_rewritten=rewritten,publications_unchanged=True,price_regression_passed=True)))
 if os.environ.get('AOKB_REVIEW_APPLY')!='1':transaction.set_rollback(True);print('DRY RUN; rolled back')
