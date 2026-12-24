"""Import specified complete files into draft only; never activate NSI or publish."""
import hashlib, json, csv
from pathlib import Path
from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from nsi.services.importer import stage
from nsi.services.parser import OID
from pages.models import PaidServiceList
from pages.paid_services import reconcile
from nsi.storage import private_source_storage

class Command(BaseCommand):
    help='Подготовить полный НСИ и сопоставление Excel с прейскурантом только в черновике.'
    def add_arguments(self,p):
        for key in ('nsi','xlsx','pdf','report'):p.add_argument('--'+key,type=Path,required=True)
        p.add_argument('--nsi-version',required=True)
        p.add_argument('--expected-revision',type=int,required=True)
    def handle(self,*args,**o):
        import openpyxl
        from django.core.files.base import ContentFile
        raw=o['nsi'].read_bytes();version,stats,_=stage(raw,o['nsi'].name,OID,o['nsi_version'])
        workbook=openpyxl.load_workbook(o['xlsx'],read_only=True,data_only=True)
        try:
            table=iter(workbook['Прейскурант'].values);next(table);items=[]
            for ordinal,row in enumerate(table,2):
                if not row or not any(v is not None for v in row):continue
                if len(items)>=20000:raise CommandError('Превышен лимит строк.')
                def value(i):return '' if i>=len(row) or row[i] is None else str(row[i]).strip()
                items.append(dict(id=str(ordinal),source_row=ordinal,code=value(2),title=value(3),amount=value(4),
                    group=' / '.join(value(i) for i in (5,6,7) if value(i)),source_page=value(8),recognition_note=value(9)))
        finally:workbook.close()
        items=reconcile(items,version)
        storage=private_source_storage()
        with transaction.atomic():
            existing=PaidServiceList.objects.select_for_update().filter(pk=1).first()
            current=existing.revision if existing else 0
            if current!=o['expected_revision']:raise CommandError('Черновик изменился. Импорт остановлен.')
            obj=existing or PaidServiceList(pk=1,revision=0)
            # Originals stay private. A filename is never treated as approval/date evidence.
            stored={}
            for kind in ('xlsx','pdf'):
                raw=o[kind].read_bytes();digest=hashlib.sha256(raw).hexdigest()
                name='paid-services/'+digest+o[kind].suffix.lower()
                if not storage.exists(name):storage.save(name,ContentFile(raw))
                stored[kind]=dict(file=name,sha256=digest)
            obj.draft=dict(title='Прейскурант платных медицинских услуг',nsi_version=version.pk,nsi_version_name=version.version,
                sources=stored,valid_from='',checked_on='',approval_note='',items=items,imported_at=timezone.now().isoformat())
            obj.revision+=1;obj.save_sections()
            o['report'].parent.mkdir(parents=True,exist_ok=True)
            fields=['id','source_row','source_page','code','title','group','amount','nsi_id','nsi_name','decision','flags','recognition_note']
            with o['report'].open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(items)
        self.stdout.write(f'Черновик сохранён: {len(items)} строк; публикация не менялась.')
