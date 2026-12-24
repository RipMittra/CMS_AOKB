"""Private source viewing and explicit, revision-pinned tariff decisions."""
import copy, csv, hashlib, io
from datetime import date
from decimal import Decimal, InvalidOperation
from django.db.models import Q
from django.http import FileResponse, HttpResponse
from django.utils import timezone
from rest_framework.response import Response
from .cms_api import CmsAPIView
from .cms_service import CmsError, broad
from .models import PaidServiceList
from nsi.models import NsiMedicalService
from nsi.storage import private_source_storage
from nsi.services.parser import normalize_code

def fail(message,code='validation_error',status=400):raise CmsError(code,message,status)

def workspace(request):
    if not broad(request.user):fail('Раздел доступен редактору и администратору.','permission_denied',403)
    obj=PaidServiceList.objects.filter(pk=1).first()
    if obj is None:fail('Черновик ещё не загружен.','not_found',404)
    expected=request.query_params.get('revision','')
    if not isinstance(expected,str) or not expected.isascii() or not expected.isdecimal() or int(expected)!=obj.revision:
        fail('Источник относится к другой ревизии. Загрузите текущий черновик.','revision_conflict',409)
    obj.draft=obj.read_section('draft')
    return obj

def item_in(draft,pk):
    row=next((x for x in draft.get('items',[]) if x['id']==pk),None)
    if row is None:fail('Строка не найдена.','not_found',404)
    return row

def source_bytes(draft,kind):
    source=draft.get('sources',{}).get(kind,{})
    name=source.get('file')
    if not isinstance(name,str) or not name.startswith('paid-services/') or '..' in name.split('/') or chr(92) in name:
        fail('Оригинал отсутствует. Повторно загрузите редакцию.','source_missing',409)
    try:
        with private_source_storage().open(name,'rb') as f:raw=f.read(20*1024*1024+1)
    except OSError:fail('Оригинал недоступен.','source_missing',409)
    if len(raw)>20*1024*1024 or hashlib.sha256(raw).hexdigest()!=source.get('sha256'):
        fail('Оригинал отличается от импортированного. Повторите подготовку.','source_changed',409)
    return raw

def positive(value,maximum,label):
    if not isinstance(value,str) or not value.isascii() or not value.isdecimal() or not 1<=int(value)<=maximum:
        fail('Некорректный '+label)
    return int(value)

class PaidServiceSource(CmsAPIView):
    def get(self,request,pk):
        obj=workspace(request);row=item_in(obj.draft,pk)
        import openpyxl
        raw=source_bytes(obj.draft,'xlsx')
        book=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
        try:
            sheet=book['Прейскурант'];number=row.get('source_row')
            if type(number) is not int or not 2<=number<=1048576:fail('Для строки не указана позиция Excel.')
            def values(cells):return [None if x is None else str(x) for x in cells]
            headers=values(next(sheet.iter_rows(min_row=1,max_row=1,values_only=True)))
            first=max(2,number-2)
            context=[dict(number=first+i,values=values(cells),selected=first+i==number)
                     for i,cells in enumerate(sheet.iter_rows(min_row=first,max_row=number+2,values_only=True))]
        finally:book.close()
        return Response(dict(revision=obj.revision,headers=headers,rows=context,source_row=number,
            source_page=row.get('source_page',''),recognition_note=row.get('recognition_note',''),
            xlsx_sha256=obj.draft['sources']['xlsx']['sha256'],pdf_sha256=obj.draft['sources']['pdf']['sha256']))

class PaidServicePdf(CmsAPIView):
    def get(self,request,pk):
        obj=workspace(request);row=item_in(obj.draft,pk);raw=source_bytes(obj.draft,'pdf')
        if request.query_params.get('download')=='1':
            response=FileResponse(io.BytesIO(raw),as_attachment=True,filename='price-source.pdf',content_type='application/pdf')
        else:
            import pypdfium2 as pdfium
            try:document=pdfium.PdfDocument(raw)
            except Exception:fail('Не удалось открыть оригинал PDF.','source_unreadable',409)
            try:
                number=positive(request.query_params.get('page',str(row.get('source_page',''))),len(document),'номер страницы PDF')
                page=document[number-1]
                try:
                    width,height=page.get_size()
                    if width<=0 or height<=0 or width*height>12_000_000:fail('Размер страницы превышает допустимый.')
                    bitmap=page.render(scale=min(1.5,1600/max(width,height)))
                    try:
                        output=io.BytesIO();bitmap.to_pil().save(output,format='PNG')
                    finally:bitmap.close()
                finally:page.close()
            finally:document.close()
            response=HttpResponse(output.getvalue(),content_type='image/png')
        response['Cache-Control']='private, no-store';response['X-Content-Type-Options']='nosniff'
        return response

class PaidServiceNsi(CmsAPIView):
    def get(self,request):
        obj=workspace(request);q=request.query_params.get('q','').strip()
        if len(q)>200:fail('Слишком длинный запрос.')
        offset=request.query_params.get('offset','0')
        if not offset.isascii() or not offset.isdecimal() or len(offset)>7:fail('Некорректная страница поиска.')
        qs=NsiMedicalService.objects.filter(version_id=obj.draft.get('nsi_version'),is_active=True).order_by('normalized_code','pk')
        if q:qs=qs.filter(Q(name__icontains=q)|Q(normalized_code__icontains=normalize_code(q)))
        start=int(offset);rows=list(qs[start:start+21])
        return Response(dict(version=obj.draft.get('nsi_version_name'),items=[dict(id=x.pk,code=x.code,name=x.name) for x in rows[:20]],
            next_offset=start+20 if len(rows)>20 else None))

def bounded(value,limit,label,required=False):
    if not isinstance(value,str) or len(value)>limit or (required and not value.strip()):fail('Проверьте поле «'+label+'».')
    return value.strip()

def review_one(draft,item,data,user):
    decision=data.get('decision');reason=bounded(data.get('reason',''),2000,'Причина решения',True)
    if decision not in ('include','exclude'):fail('Выберите включение или исключение.')
    previous={k:copy.deepcopy(item.get(k)) for k in ('title','group','amount','nsi_id','public_code','decision','reason')}
    if decision=='include':
        if data.get('source_verified') is not True:fail('Подтвердите сверку строки с Excel и PDF.')
        selected=data.get('nsi_id')
        if type(selected) is not int:fail('Выберите нормативную запись.')
        nsi=NsiMedicalService.objects.filter(pk=selected,version_id=draft.get('nsi_version'),is_active=True).first()
        if nsi is None:fail('Запись не принадлежит версии НСИ этого черновика.')
        changes=data.get('changes',{})
        if not isinstance(changes,dict) or set(changes)-{'title','group','amount'}:fail('Некорректные исправления.')
        title=bounded(changes.get('title',item['title']),500,'Наименование',True)
        group=bounded(changes.get('group',item['group']),1000,'Группа',True)
        amount=bounded(changes.get('amount',item['amount']),30,'Стоимость',True)
        from .price_import.parser import amount as parse_amount, ImportError
        try:money=parse_amount(amount)
        except ImportError:fail('Укажите корректную стоимость из документа.')
        # Preserve source values separately from corrected public fields.
        item.setdefault('source_values',{k:copy.deepcopy(item.get(k)) for k in ('code','title','group','amount')})
        item.update(title=title,group=group,amount=format(money,'f'),nsi_id=nsi.pk,nsi_name=nsi.name,public_code=nsi.code)
    item.update(decision=decision,reason=reason,reviewed=True,reviewed_by=user.pk,reviewed_at=timezone.now().isoformat())
    history=item.setdefault('review_history',[])
    history.append(dict(before=previous,after={k:copy.deepcopy(item.get(k)) for k in previous},actor=user.pk,at=item['reviewed_at'],
        source_verified=data.get('source_verified') is True,source_hashes={k:v.get('sha256') for k,v in draft.get('sources',{}).items()}))
    if len(history)>100:fail('Слишком много исправлений строки. Подготовьте новую редакцию.')

def apply_review(draft,data,user):
    if data['action']=='review':review_one(draft,item_in(draft,data.get('id')),data,user);return
    ids=data.get('ids')
    if not isinstance(ids,list) or not 1<=len(ids)<=100 or any(not isinstance(x,str) for x in ids) or len(set(ids))!=len(ids):
        fail('Выберите от одной до ста разных строк.')
    if data.get('source_verified') is not True:fail('Подтвердите сверку каждой выбранной строки.')
    for pk in ids:
        row=item_in(draft,pk)
        # Batch acceptance never resolves codes, titles or duplicate disagreements.
        if not row.get('nsi_id') or set(row.get('flags',[]))-{'source_recognition_review'}:
            fail('В подборке есть строки с расхождением кодов или названий. Сверьте их по одной.')
        review_one(draft,row,{**data,'decision':'include','nsi_id':row['nsi_id']},user)

class PaidServiceDecisions(CmsAPIView):
    def get(self,request):
        obj=workspace(request);out=io.StringIO()
        fields=['id','source_row','source_page','code','public_code','title','group','amount','nsi_id','nsi_name','decision','reason','reviewed_by','reviewed_at','recognition_note','source_title','source_group','source_amount','flags']
        writer=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore');writer.writeheader()
        # Spreadsheet formula escaping is for export only; source/public values stay unchanged.
        for original in obj.draft.get('items',[]):
            row={**original,**{'source_'+key:original.get('source_values',original).get(key,'') for key in ('title','group','amount')}}
            writer.writerow({k:("'"+str(row.get(k,'')) if str(row.get(k,'')).startswith(('=','+','-','@')) else row.get(k,'')) for k in fields})
        response=HttpResponse('﻿'+out.getvalue(),content_type='text/csv; charset=utf-8')
        response['Content-Disposition']='attachment; filename="paid-service-decisions.csv"'
        return response
