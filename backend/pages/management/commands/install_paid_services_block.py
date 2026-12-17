import copy, uuid, json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from pages.models import Page
from pages.page_document import normalize_document

class Command(BaseCommand):
    help='Подключить блок опубликованного прейскуранта только к черновику страницы услуг.'
    def add_arguments(self,p):
        p.add_argument('--expected-revision',type=int,required=True)
        p.add_argument('--backup',type=Path,required=True)
    @transaction.atomic
    def handle(self,*args,**o):
        page=Page.objects.select_for_update().get(slug='services',parent__isnull=True)
        if page.draft_revision!=o['expected_revision']:raise CommandError('Черновик изменился; подключение остановлено.')
        document=copy.deepcopy(page.content)
        o['backup'].parent.mkdir(parents=True,exist_ok=True)
        o['backup'].write_text(json.dumps(dict(id=page.pk,revision=page.draft_revision,content=document),ensure_ascii=False),encoding='utf-8')
        def find(nodes):
            for block in nodes:
                if block['type']=='section' and block.get('data',{}).get('title')=='Услуги':return block
                child=find(block.get('children',[]))
                if child:return child
        section=find(document['blocks'])
        if not section:raise CommandError('Вкладка «Услуги» не найдена. Ручное содержимое не заменено.')
        if not any(x['type']=='serviceCatalog' and x.get('data',{}).get('priceList') for x in section.get('children',[])):
            for block in section.get('children',[]):
                if block['type']=='infoTiles' and block.get('data',{}).get('displayMode')=='list':block['hidden']=True
            section.setdefault('children',[]).insert(0,dict(id=str(uuid.uuid4()),type='serviceCatalog',name='Прейскурант платных медицинских услуг',data=dict(title='Прейскурант платных медицинских услуг',priceList=True,source='published_services',searchable=True,showCategories=True),style={},responsive={}))
            page.content=normalize_document(document);page.draft_revision+=1;page.save(update_fields=['content','draft_revision','updated_at'])
        self.stdout.write('Блок подключён к черновику страницы. Публикация страницы не менялась.')
