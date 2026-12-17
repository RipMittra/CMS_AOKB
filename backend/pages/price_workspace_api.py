"""R3 price administration. Legacy public price readers remain unchanged."""
import hashlib
from django.db import transaction, IntegrityError
from django.db.models import Count, Max, Q
from django.utils import timezone
from datetime import timedelta
from django.core.files.base import ContentFile
from django.http import FileResponse, HttpResponse
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from nsi.models import NsiDictionary, NsiMedicalService
from nsi.repository import represent as _nsi_data
from nsi.services.parser import OID, normalize_code
from .models import (PriceListRevision, PriceItem, PricePosition, PriceImport, PriceImportRow,
                     MediaAsset, Service, PriceRevisionSupersession)
from .services_api import ServiceBase, payload, replay, complete
from .cms_service import CmsError, lock_site, roles, uuid_value
from .cms_api import CmsAPIView
from .service_validation import obj, text, sources
from .prices_api import parse_date, price_current
from .price_import.parser import parse, amount, MAX_FILE, MAX_ROWS, ImportError
from .price_import.pdf_parser import PDF_KINDS, page_png


class PriceView(ServiceBase):
    def handle_exception(self, exc):
        if isinstance(exc, ImportError):
            exc = CmsError('price_validation', str(exc), 400)
        return super().handle_exception(exc)


def access(user, write=False, confirm=False):
    r = roles(user)
    if 'Administrator' in r: return
    if 'Editor' in r and not confirm and (not write or user.has_perm('pages.change_priceitem')):
        return
    raise CmsError('permission_denied', 'Недостаточно прав для управления ценами.', 403)


def fail(message, code='price_validation', status=400):
    raise CmsError(code, message, status)


def get(model, pk, lock=False):
    row = (model.objects.select_for_update() if lock else model.objects).filter(pk=pk).first()
    if row is None: fail('Запись не найдена.', 'not_found', 404)
    return row


def active_version():
    d = NsiDictionary.objects.select_for_update().filter(oid=OID).first()
    if not d or not d.active_version_id: fail('Сначала активируйте НСИ.', 'nsi_required', 409)
    return d.active_version_id


def draft(rev, expected):
    if rev.confirmed_at: fail('Подтверждённая редакция неизменяема.', 'price_confirmed', 409)
    if type(expected) is not int or expected != rev.draft_revision:
        fail('Редакция изменилась. Обновите список.', 'revision_conflict', 409)


def bump(row, field='draft_revision'):
    setattr(row, field, getattr(row, field)+1)
    row.save(update_fields=[field])


def revision_data(row):
    replacement=PriceRevisionSupersession.objects.filter(previous=row).first()
    end=row.valid_until
    if replacement:
        cutoff=replacement.effective_from-timedelta(days=1)
        end=min(end,cutoff) if end else cutoff
    return dict(id=str(row.pk), title=row.title, source_url=row.source_url,
                valid_from=str(row.valid_from) if row.valid_from else None,
                valid_until=str(row.valid_until) if row.valid_until else None,
                confirmed=bool(row.confirmed_at), current=price_current(row),
                effective_until=end.isoformat() if end else None,
                draft_revision=row.draft_revision, document_id=row.document_id,
                count=row.item_count if hasattr(row,'item_count') else row.items.count())


def nsi_data(row):
    value=_nsi_data(row)
    if value.get('date_out'): value['date_out']=value['date_out'].isoformat()
    return value


def item_data(row):
    return dict(id=str(row.pk), position_id=str(row.position_id) if row.position_id else None,
                title=row.title, code=row.code, amount=format(row.amount,'.2f'), unit=row.unit,
                service_type=row.service_type, nsi=nsi_data(row.nsi) if row.nsi_id else None)


def page(qs, request, serializer):
    try:
        limit=int(request.query_params.get('limit','50')); offset=int(request.query_params.get('offset','0'))
    except ValueError: fail('Некорректная страница.')
    if not 1<=limit<=100 or not 0<=offset<=1000000: fail('Некорректная страница.')
    total=qs.count()
    return dict(items=[serializer(row) for row in qs[offset:offset+limit]],total=total,
                next_offset=offset+limit if offset+limit<total else None)


def run(request, resource, action, status=200, confirm=False):
    access(request.user, True, confirm)
    data=payload(request)
    if not isinstance(data,dict): fail('Некорректный запрос.')
    operation=uuid_value(data.get('operation_id'),'operation_id')
    with transaction.atomic():
        _,user=lock_site(request.user); access(user,True,confirm)
        key,digest,old=replay(user,request.method,resource,operation,data)
        if old is not None: return Response(old,status=status)
        result=action(data,user)
        complete(key,digest,result,status)
        return Response(result,status=status)


def metadata(data):
    title=text(data['title'],300,True).strip()
    url=sources([{'url':data['source_url']}])[0]['url']
    start=parse_date(data['valid_from']) if data.get('valid_from') else None
    end=parse_date(data['valid_until']) if data.get('valid_until') else None
    if end and (not start or end<start): fail('Некорректный период действия.')
    doc=None
    if data.get('document_id') is not None:
        if type(data['document_id']) is not int: fail('Некорректный PDF.')
        doc=MediaAsset.objects.filter(pk=data['document_id'],mime_type='application/pdf').first()
        if not doc: fail('Выберите PDF из медиатеки.')
    return dict(title=title,source_url=url,valid_from=start,valid_until=end,document=doc)


def checked_fields(data, version):
    kind=data.get('service_type')
    title=text(data.get('title'),500,True).strip()
    unit=text(data.get('unit',''),100).strip()
    if not isinstance(data.get('amount'),str): fail('Передайте стоимость десятичной строкой.')
    price=amount(data['amount'])
    nsi=None
    if kind=='medical':
        pk=data.get('nsi_id')
        if type(pk) is not int: fail('Выберите запись НСИ.')
        nsi=NsiMedicalService.objects.filter(pk=pk,version_id=version,is_active=True).exclude(normalized_code='').first()
        if not nsi: fail('Выбранная запись НСИ не действует в используемой версии.')
        code=nsi.code
    elif kind=='nonmedical':
        if data.get('nsi_id') is not None: fail('Немедицинская позиция не связывается с НСИ.')
        code=text(data.get('code'),100,True).strip()
    else: fail('Укажите тип услуги.')
    return dict(title=title,unit=unit,amount=price,service_type=kind,nsi=nsi,code=code)


class Revisions(PriceView):
    def get(self,request):
        access(request.user)
        result=page(PriceListRevision.objects.annotate(item_count=Count('items')),request,revision_data)
        r=roles(request.user)
        result['can_write']='Administrator' in r or request.user.has_perm('pages.change_priceitem')
        result['can_confirm']='Administrator' in r
        return Response(result)

    def post(self,request):
        def action(data,user):
            obj(data,{'operation_id','title','source_url','valid_from','valid_until','document_id','base_id'},
                ['operation_id','title','source_url'])
            fields=metadata(data)
            base=get(PriceListRevision,uuid_value(data['base_id'],'base_id'),True) if data.get('base_id') else None
            if base and not base.confirmed_at: fail('Копировать можно подтверждённую редакцию.')
            revision=PriceListRevision.objects.create(**fields)
            if base:
                PriceItem.objects.bulk_create([PriceItem(revision=revision,position_id=r.position_id or PricePosition.objects.create(created_by=user).pk,
                    service_type=r.service_type,nsi_id=r.nsi_id,code=r.code,title=r.title,amount=r.amount,unit=r.unit,order=r.order)
                    for r in base.items.all()],batch_size=500)
            return revision_data(revision)
        return run(request,'/api/cms/price-workspace/revisions/',action,201)


class Revision(PriceView):
    def patch(self,request,pk):
        def action(data,user):
            obj(data,{'operation_id','expected_revision','title','source_url','valid_from','valid_until','document_id'},
                ['operation_id','expected_revision','title','source_url'])
            row=get(PriceListRevision,pk,True); draft(row,data['expected_revision'])
            for k,v in metadata(data).items(): setattr(row,k,v)
            row.draft_revision+=1; row.save()
            return revision_data(row)
        return run(request,f'/api/cms/price-workspace/revisions/{pk}/',action)


class Items(PriceView):
    def get(self,request,pk):
        access(request.user); rev=get(PriceListRevision,pk)
        qs=rev.items.select_related('nsi')
        q=request.query_params.get('q','').strip(); kind=request.query_params.get('type','')
        if len(q)>200 or kind not in ('','medical','nonmedical','legacy'): fail('Некорректный фильтр.')
        if q:
            cond=Q(title__icontains=q)|Q(code__icontains=q)|Q(nsi__normalized_code__contains=normalize_code(q))
            if q.isascii() and q.isdecimal() and len(q)<=18: cond|=Q(nsi__external_id=int(q))
            qs=qs.filter(cond)
        if kind: qs=qs.filter(service_type__isnull=True) if kind=='legacy' else qs.filter(service_type=kind)
        return Response({**page(qs,request,item_data),'revision':revision_data(rev)})

    def post(self,request,pk):
        def action(data,user):
            obj(data,{'operation_id','expected_revision','title','code','amount','unit','service_type','nsi_id'},
                ['operation_id','expected_revision','title','amount','service_type'])
            rev=get(PriceListRevision,pk,True); draft(rev,data['expected_revision'])
            fields=checked_fields(data,active_version() if data['service_type']=='medical' else None)
            order=(rev.items.aggregate(last=Max('order'))['last'] or 0)+1
            row=PriceItem.objects.create(revision=rev,position=PricePosition.objects.create(created_by=user),order=order,**fields)
            bump(rev)
            return dict(item=item_data(row),revision=revision_data(rev))
        return run(request,f'/api/cms/price-workspace/revisions/{pk}/items/',action,201)


class Item(PriceView):
    def patch(self,request,pk):
        def action(data,user):
            obj(data,{'operation_id','expected_revision','title','code','amount','unit','service_type','nsi_id'},
                ['operation_id','expected_revision','title','amount','service_type'])
            row=get(PriceItem,pk,True); rev=get(PriceListRevision,row.revision_id,True); draft(rev,data['expected_revision'])
            fields=checked_fields(data,active_version() if data['service_type']=='medical' else None)
            # Do not silently change a stable identity inherited from another edition.
            if row.position_id and PriceItem.objects.filter(position_id=row.position_id).exclude(pk=row.pk).exists():
                if row.service_type!=fields['service_type'] or normalize_code(row.code)!=normalize_code(fields['code']) or row.title.strip().casefold()!=fields['title'].casefold() or row.unit!=fields['unit']:
                    fail('Изменение классификации, названия или единицы скопированной позиции требует проверенного сопоставления при импорте либо новой позиции.')
            for k,v in fields.items(): setattr(row,k,v)
            if not row.position_id: row.position=PricePosition.objects.create(created_by=user)
            row.save(); bump(rev)
            return dict(item=item_data(row),revision=revision_data(rev))
        return run(request,f'/api/cms/price-workspace/items/{pk}/',action)

    def delete(self,request,pk):
        def action(data,user):
            obj(data,{'operation_id','expected_revision'},['operation_id','expected_revision'])
            row=get(PriceItem,pk,True); rev=get(PriceListRevision,row.revision_id,True); draft(rev,data['expected_revision'])
            if Service.objects.filter(price_links__contains=[{'item_id':str(pk)}]).exists():
                fail('На позицию ссылается услуга. Сначала снимите связь.', 'price_in_use',409)
            row.delete(); bump(rev)
            return dict(revision=revision_data(rev))
        return run(request,f'/api/cms/price-workspace/items/{pk}/',action)


def document_hash(doc):
    if not doc or doc.mime_type!='application/pdf': fail('Привяжите утверждённый PDF.')
    h=hashlib.sha256()
    try:
        with doc.file.open('rb') as f:
            if not f.read(5)==b'%PDF-': fail('Документ не является PDF.')
            f.seek(0)
            for chunk in iter(lambda:f.read(65536),b''): h.update(chunk)
    except OSError: fail('Файл утверждённого документа недоступен.')
    return h.hexdigest()


def overlaps(row):
    if not row.valid_from:
        return PriceListRevision.objects.none()
    qs=PriceListRevision.objects.filter(confirmed_at__isnull=False).exclude(pk=row.pk).filter(
        Q(valid_until__isnull=True)|Q(valid_until__gte=row.valid_from)).filter(
        Q(supersession__isnull=True)|Q(supersession__effective_from__gt=row.valid_from))
    if row.valid_until:
        qs=qs.filter(Q(valid_from__isnull=True)|Q(valid_from__lte=row.valid_until))
    return qs

def replacement_candidate(row):
    rows=list(overlaps(row)[:2])
    if len(rows)!=1: return None
    old=rows[0]
    if not old.valid_from or old.valid_from>=row.valid_from or PriceRevisionSupersession.objects.filter(previous=old).exists():
        return None
    return old

def confirmation_fingerprint(row,sha=None,previous=None):
    # The revision counter covers every supported edit, document hash detects replaced files.
    return hashlib.sha256(f'{row.pk}:{row.draft_revision}:{sha or document_hash(row.document)}:{previous.pk if previous else ""}'.encode()).hexdigest()


class Confirm(PriceView):
    def get(self,request,pk):
        access(request.user,confirm=True)
        row=get(PriceListRevision,pk)
        if row.confirmed_at: fail('Редакция уже подтверждена.')
        previous=replacement_candidate(row)
        return Response(dict(revision=revision_data(row),review_fingerprint=confirmation_fingerprint(row,previous=previous),
            replacement=dict(id=str(previous.pk),title=previous.title,effective_from=row.valid_from.isoformat()) if previous else None))
    def post(self,request,pk):
        def action(data,user):
            obj(data,{'operation_id','expected_revision','verified','review_fingerprint','supersedes_id'},['operation_id','expected_revision','verified'])
            row=get(PriceListRevision,pk,True); draft(row,data['expected_revision'])
            if data['verified'] is not True: fail('Подтвердите сверку всех строк, сумм и периода с PDF.')
            if not row.valid_from or not row.items.exists(): fail('Укажите начало действия и добавьте позиции.')
            version=active_version() if row.items.filter(service_type='medical').exists() else None
            if row.items.filter(Q(position__isnull=True)|Q(service_type__isnull=True)|Q(code='')|Q(title='')).exists():
                fail('Уточните тип, название, код и постоянную позицию каждой строки.')
            if row.items.filter(service_type='medical').exclude(nsi__version_id=version,nsi__is_active=True).exists():
                fail('Обновите связи с действующим НСИ.')
            for item in row.items.filter(service_type='medical').select_related('nsi'):
                if not item.nsi.normalized_code or item.code!=item.nsi.code: fail('Проверьте код НСИ.')
            previous=replacement_candidate(row)
            if overlaps(row).exists():
                if not previous or data.get('supersedes_id')!=str(previous.pk):
                    fail('Период пересекается с другой редакцией. Подтвердите явную замену по документу.', 'price_period_conflict',409)
            elif data.get('supersedes_id'):
                fail('Заменяемая редакция изменилась. Повторите проверку.','review_changed',409)
            sha=document_hash(row.document)
            if data.get('review_fingerprint')!=confirmation_fingerprint(row,sha,previous): fail('Документ или редакция изменились. Повторите сверку.','review_changed',409)
            row.document_sha256=sha
            row.confirmed_by=user;row.confirmed_at=timezone.now();row.draft_revision+=1;row.save()
            if previous:
                PriceRevisionSupersession.objects.create(previous=previous,next=row,
                    effective_from=row.valid_from,source_document=row.document,source_sha256=sha,actor=user)
            return revision_data(row)
        return run(request,f'/api/cms/price-workspace/revisions/{pk}/confirm/',action,confirm=True)


def import_data(job):
    doc_id=job.diagnostics.get('approved_document_id')
    doc=MediaAsset.objects.filter(pk=doc_id,mime_type='application/pdf').first() if doc_id else None
    return dict(approved_document_url=doc.file.url if doc else None,id=str(job.pk),status=job.status,import_revision=job.import_revision,
                source_type=job.source_type,progress=job.progress,filename=job.diagnostics.get('filename', ''),base_revision_id=str(job.base_revision_id) if job.base_revision_id else None,
                target_revision_id=str(job.target_revision_id) if job.target_revision_id else None,
                diagnostics=job.diagnostics,total=job.rows.count(),
                remaining=job.rows.exclude(status__in=['verified','excluded','imported']).count())


def row_data(row):
    return dict(id=str(row.pk),ordinal=row.ordinal,source_sheet=row.source_sheet,source_row=row.source_row,
                source_page=row.source_page,source_bbox=row.source_bbox,raw_title=row.raw_title,raw_code=row.raw_code,raw_amount=row.raw_amount,
                raw_group=row.raw_group,title=row.title,code=row.code,amount=format(row.amount,'.2f') if row.amount is not None else None,
                unit=row.unit,service_type=row.service_type,flags=row.flags,status=row.status,row_revision=row.row_revision,
                candidate_nsi=nsi_data(row.candidate_nsi) if row.candidate_nsi_id else None,
                selected_nsi=nsi_data(row.selected_nsi) if row.selected_nsi_id else None,
                candidate_position_id=str(row.candidate_position_id) if row.candidate_position_id else None,
                selected_position_id=str(row.selected_position_id) if row.selected_position_id else None,
                exclusion_reason=row.exclusion_reason,
                batch_eligible=bool(row.price_import.source_type not in PDF_KINDS and row.status=='review' and row.candidate_nsi_id and row.title.strip() and row.amount is not None and all(f=='Сверьте с утверждённым документом' for f in row.flags)))


def check_job(job, expected):
    if job.status not in ('review','verified') or type(expected) is not int or expected!=job.import_revision:
        fail('Импорт изменился или завершён. Обновите сведения.','revision_conflict',409)


def stage_rows(job, rows):
    version=job.pinned_nsi_version_id
    base=job.base_revision
    records={r.normalized_code:r for r in NsiMedicalService.objects.filter(version_id=version,is_active=True).exclude(normalized_code='')}
    from collections import defaultdict
    positions=defaultdict(list)
    if base:
        for p in base.items.exclude(position__isnull=True):
            positions[(normalize_code(p.code),p.title.strip().casefold(),p.unit)].append(p.position_id)
    staging=[]
    for data in rows:
        data=dict(data,flags=list(data['flags']))
        candidate=records.get(normalize_code(data['code']))
        data['flags'].append('Сверьте с утверждённым документом')
        if candidate and candidate.name.strip().casefold()!=data['title'].casefold(): data['flags'].append('Название отличается от НСИ')
        if not candidate: data['flags'].append('Уточните классификацию')
        old=positions[(normalize_code(data['code']),data['title'].casefold(),data['unit'])]
        staging.append(PriceImportRow(price_import=job,**data,candidate_nsi=candidate,selected_nsi=candidate,
            service_type='medical' if candidate else None,candidate_position_id=old[0] if len(old)==1 else None,status='review'))
    return staging


class Imports(CmsAPIView):
    def handle_exception(self,exc):
        if isinstance(exc,IntegrityError):
            exc=CmsError('write_conflict','Конфликт при импорте. Повторите загрузку.',409)
        return super().handle_exception(exc)
    parser_classes=[MultiPartParser]
    def get(self,request):
        access(request.user)
        return Response(page(PriceImport.objects.order_by('-created_at'),request,import_data))
    def post(self,request):
        access(request.user,True)
        upload=request.FILES.get('file')
        if not upload or upload.size>MAX_FILE or len(request.FILES)!=1: fail('Выберите XLSX, CSV или PDF до 20 МиБ.')
        raw=upload.read(MAX_FILE+1)
        is_pdf=upload.name.lower().endswith('.pdf')
        if is_pdf:
            if not raw.startswith(b'%PDF-') or len(raw)>MAX_FILE: fail('Некорректный PDF.')
            kind,rows='pdf',[]
        else:
            try: kind,rows=parse(raw,upload.name)
            except ImportError as exc: fail(str(exc))
        checksum=hashlib.sha256(raw).hexdigest()
        stored=None
        try:
            with transaction.atomic():
                _,user=lock_site(request.user);access(user,True)
                version=active_version()
                base_id=request.data.get('base_revision_id')
                base=get(PriceListRevision,uuid_value(base_id,'base_revision_id')) if base_id else None
                if base and not base.confirmed_at: fail('Выберите подтверждённую исходную редакцию.')
                approved_id=request.data.get('document_id')
                approved=None;approved_hash=''
                if approved_id:
                    if not str(approved_id).isascii() or not str(approved_id).isdecimal() or len(str(approved_id))>18: fail('Некорректный PDF.')
                    approved=MediaAsset.objects.filter(pk=int(approved_id),mime_type='application/pdf').first()
                    approved_hash=document_hash(approved)
                    if is_pdf and approved_hash!=checksum: fail('Загруженный PDF отличается от выбранного документа.')
                existing=PriceImport.objects.filter(checksum=checksum,pinned_nsi_version_id=version,base_revision=base,
                    diagnostics__approved_document_id=approved.pk if approved else None,
                    diagnostics__approved_document_sha256=approved_hash).exclude(status__in=['cancelled','failed']).first()
                if existing: return Response(import_data(existing))
                job=PriceImport(checksum=checksum,source_type=kind,pinned_nsi_version_id=version,base_revision=base,created_by=user,status='uploaded' if is_pdf else 'review',progress=0 if is_pdf else 100)
                staging=stage_rows(job,rows)
                job.diagnostics={'filename':upload.name[:255],'approved_document_id':approved.pk if approved else None,
                                 'approved_document_sha256':approved_hash,'parsed_rows':len(rows),'matched_codes':sum(bool(r.candidate_nsi_id) for r in staging)}
                job.source_file.save(upload.name,ContentFile(raw),save=False)
                stored=(job.source_file.storage,job.source_file.name)
                job.save()
                # FK IDs are set after saving the unsaved job.
                for row in staging: row.price_import_id=job.pk
                PriceImportRow.objects.bulk_create(staging,batch_size=500)
                result=import_data(job)
            return Response(result,status=201)
        except Exception:
            if stored:
                try: stored[0].delete(stored[1])
                except OSError: pass
            raise


class ImportSource(CmsAPIView):
    def get(self,request,pk):
        access(request.user);job=get(PriceImport,pk)
        try:
            f=job.source_file.open('rb')
        except OSError: fail('Исходный файл недоступен.','not_found',404)
        response=FileResponse(f,as_attachment=True,filename=job.diagnostics.get('filename') or 'source',
                              content_type='application/octet-stream')
        response['X-Content-Type-Options']='nosniff'
        response['Cache-Control']='private, no-store'
        return response


class ImportRows(PriceView):
    def get(self,request,pk):
        access(request.user);job=get(PriceImport,pk)
        qs=job.rows.select_related('candidate_nsi','selected_nsi','price_import')
        state=request.query_params.get('state','pending')
        if state=='pending': qs=qs.exclude(status__in=['verified','excluded','imported'])
        elif state!='all': fail('Некорректный фильтр.')
        page_number=request.query_params.get('source_page')
        if page_number:
            if not page_number.isascii() or not page_number.isdecimal() or len(page_number)>6 or not 1<=int(page_number)<=100000:
                fail('Некорректная страница.')
            qs=qs.filter(source_page=int(page_number))
        return Response({**page(qs,request,row_data),'job':import_data(job)})


class ReviewRow(PriceView):
    def post(self,request,pk):
        def action(data,user):
            obj(data,{'operation_id','expected_revision','row_revision','action','title','code','unit','amount','service_type','nsi_id','position_id','verified','reason'},
                ['operation_id','expected_revision','row_revision','action','verified'])
            row=get(PriceImportRow,pk,True);job=get(PriceImport,row.price_import_id,True);check_job(job,data['expected_revision'])
            if type(data['row_revision']) is not int or data['row_revision']!=row.row_revision or data['verified'] is not True:
                fail('Строка изменилась или не подтверждена.','revision_conflict',409)
            if active_version()!=job.pinned_nsi_version_id: fail('НСИ изменился. Создайте новый импорт.','nsi_changed',409)
            if data['action']=='exclude':
                row.exclusion_reason=text(data.get('reason'),2000,True).strip();row.status='excluded'
            elif data['action']=='verify':
                fields=checked_fields(data,job.pinned_nsi_version_id)
                position_id=uuid_value(data['position_id'],'position_id') if data.get('position_id') else None
                if position_id:
                    old=PriceItem.objects.filter(revision=job.base_revision,position_id=position_id).first()
                    if not old or old.service_type!=fields['service_type'] or normalize_code(old.code)!=normalize_code(fields['code']):
                        fail('Выбранная постоянная позиция не соответствует исходной редакции.')
                    if job.rows.filter(selected_position_id=position_id,status='verified').exclude(pk=pk).exists(): fail('Позиция уже связана с другой строкой.')
                row.selected_position_id=position_id
                for k,v in fields.items(): setattr(row,'selected_nsi' if k=='nsi' else k,v)
                row.exclusion_reason='';row.status='verified'
            else: fail('Неизвестное действие.')
            row.verified_by=user;row.verified_at=timezone.now();row.row_revision+=1;row.save()
            invalidate_page(job,row.source_page)
            job.status='review';job.import_revision+=1;job.save(update_fields=['status','import_revision','diagnostics'])
            return dict(row=row_data(row),job=import_data(job))
        return run(request,f'/api/cms/price-workspace/import-rows/{pk}/review/',action)


class VerifyBatch(PriceView):
    def post(self,request,pk):
        def action(data,user):
            obj(data,{'operation_id','expected_revision','rows','verified'},
                ['operation_id','expected_revision','rows','verified'])
            job=get(PriceImport,pk,True);check_job(job,data['expected_revision'])
            if data['verified'] is not True: fail('Подтвердите сверку выбранных строк.')
            if active_version()!=job.pinned_nsi_version_id: fail('НСИ изменился. Создайте новый импорт.','nsi_changed',409)
            if job.source_type in PDF_KINDS: fail('PDF требует индивидуальной сверки строк.')
            if job.base_revision_id: fail('При сравнении редакций проверяйте соответствия отдельно.')
            values=data['rows']
            if not isinstance(values,list) or not 1<=len(values)<=100: fail('Выберите от 1 до 100 строк.')
            ids={}
            for value in values:
                obj(value,{'id','row_revision'},['id','row_revision'])
                i=uuid_value(value['id'],'id')
                if i in ids or type(value['row_revision']) is not int: fail('Некорректные строки.')
                ids[i]=value['row_revision']
            rows=list(job.rows.select_for_update().filter(pk__in=list(ids)))
            if len(rows)!=len(ids): fail('Не все строки найдены.')
            for row in rows:
                if (row.row_revision!=ids[str(row.pk)] or row.status!='review' or not row.candidate_nsi_id
                    or not row.title.strip() or row.amount is None
                    or any(f!='Сверьте с утверждённым документом' for f in row.flags)):
                    fail('Есть строки с изменениями или замечаниями. Проверьте их отдельно.')
                row.code=row.candidate_nsi.code
                row.selected_nsi_id=row.candidate_nsi_id
                row.service_type='medical';row.status='verified'
                row.verified_by=user;row.verified_at=timezone.now();row.row_revision+=1
            PriceImportRow.objects.bulk_update(rows,['code','selected_nsi','service_type','status','verified_by','verified_at','row_revision'])
            bump(job,'import_revision')
            return import_data(job)
        return run(request,f'/api/cms/price-workspace/imports/{pk}/verify-batch/',action)


class CommitImport(PriceView):
    def post(self,request,pk):
        def action(data,user):
            obj(data,{'operation_id','expected_revision','verified','title','source_url','valid_from','valid_until','document_id'},
                ['operation_id','expected_revision','verified','title','source_url'])
            job=get(PriceImport,pk,True);check_job(job,data['expected_revision'])
            if data['verified'] is not True or job.rows.exclude(status__in=['verified','excluded']).exists():
                fail('Проверьте все строки и полноту документа.')
            if active_version()!=job.pinned_nsi_version_id: fail('НСИ изменился. Создайте новый импорт.','nsi_changed',409)
            if job.source_type in PDF_KINDS:
                pages=job.diagnostics.get('pages',[])
                if not pages or not all(p.get('reviewed') for p in pages):
                    fail('Сверьте полноту каждой страницы PDF.')
            rows=list(job.rows.filter(status='verified'))
            if job.source_type in PDF_KINDS:
                rows.sort(key=lambda r:(r.source_page or 0,r.ordinal))
            if not rows: fail('Нет проверенных позиций.')
            fields=metadata(data)
            if job.source_type in PDF_KINDS and (not fields['document'] or document_hash(fields['document'])!=job.checksum):
                fail('Выберите в медиатеке тот же подписанный PDF, который был загружен для распознавания.')
            approved_id=job.diagnostics.get('approved_document_id')
            if approved_id and (not fields['document'] or fields['document'].pk!=approved_id or
                document_hash(fields['document'])!=job.diagnostics.get('approved_document_sha256')):
                fail('Документ-основание изменился. Повторите проверку импорта.')
            rev=PriceListRevision.objects.create(**fields)
            # New identities are allocated in bulk; confirmed matches keep identity.
            new=[PricePosition(created_by=user) for r in rows if not r.selected_position_id]
            PricePosition.objects.bulk_create(new,batch_size=500)
            ids=iter(p.pk for p in new)
            PriceItem.objects.bulk_create([PriceItem(revision=rev,position_id=r.selected_position_id or next(ids),
                service_type=r.service_type,nsi_id=r.selected_nsi_id,title=r.title,code=r.code,amount=r.amount,
                unit=r.unit,order=i) for i,r in enumerate(rows,1)],batch_size=500)
            job.rows.filter(status='verified').update(status='imported')
            job.target_revision=rev;job.status='committed';job.import_revision+=1;job.save()
            return dict(job=import_data(job),revision=revision_data(rev))
        return run(request,f'/api/cms/price-workspace/imports/{pk}/commit/',action,201)


def invalidate_page(job,number):
    if job.source_type in PDF_KINDS:
        for page_info in job.diagnostics.get('pages',[]):
            if page_info['page']==number: page_info['reviewed']=False


def pdf_source(job):
    if job.source_type in PDF_KINDS:
        file=job.source_file
        sha=job.checksum
    else:
        doc_id=job.diagnostics.get('approved_document_id')
        doc=MediaAsset.objects.filter(pk=doc_id,mime_type='application/pdf').first() if doc_id else None
        if not doc: fail('PDF не выбран.','not_found',404)
        file=doc.file;sha=job.diagnostics.get('approved_document_sha256')
    try:
        with file.open('rb') as f: raw=f.read(MAX_FILE+1)
    except OSError: fail('PDF недоступен.','not_found',404)
    if len(raw)>MAX_FILE or hashlib.sha256(raw).hexdigest()!=sha:
        fail('Исходный PDF изменился или превышает ограничение размера.','source_changed',409)
    return raw


class ImportPage(PriceView):
    def get(self,request,pk,number):
        access(request.user)
        job=get(PriceImport,pk)
        if not 1<=number<=80: fail('Страница не найдена.','not_found',404)
        response=HttpResponse(page_png(pdf_source(job),number),content_type='image/png')
        response['Cache-Control']='private, no-store'
        response['X-Content-Type-Options']='nosniff'
        return response


class ImportRowPreview(PriceView):
    def get(self,request,pk):
        access(request.user)
        row=get(PriceImportRow,pk)
        if not row.source_page or not row.source_bbox: fail('Фрагмент недоступен.','not_found',404)
        response=HttpResponse(page_png(pdf_source(row.price_import),row.source_page,row.source_bbox),content_type='image/png')
        response['Cache-Control']='private, no-store'
        response['X-Content-Type-Options']='nosniff'
        return response


class VerifyPage(PriceView):
    def post(self,request,pk,number):
        def action(data,user):
            obj(data,{'operation_id','expected_revision','verified'},['operation_id','expected_revision','verified'])
            job=get(PriceImport,pk,True);check_job(job,data['expected_revision'])
            if job.source_type not in PDF_KINDS or data['verified'] is not True:
                fail('Подтвердите сверку страницы с оригиналом.')
            info=next((p for p in job.diagnostics.get('pages',[]) if p['page']==number),None)
            if info is None: fail('Страница не найдена.')
            if job.rows.filter(source_page=number).exclude(status__in=['verified','excluded']).exists():
                fail('Проверьте все строки этой страницы.')
            info.update(reviewed=True,reviewed_by=user.pk,reviewed_at=timezone.now().isoformat())
            job.import_revision+=1;job.save(update_fields=['diagnostics','import_revision'])
            return import_data(job)
        return run(request,f'/api/cms/price-workspace/imports/{pk}/pages/{number}/verify/',action)


class AddImportRow(PriceView):
    def post(self,request,pk):
        def action(data,user):
            obj(data,{'operation_id','expected_revision','source_page','source_row','title','code','unit','amount','service_type','nsi_id','position_id','verified'},
                ['operation_id','expected_revision','source_page','verified'])
            job=get(PriceImport,pk,True);check_job(job,data['expected_revision'])
            if job.source_type not in PDF_KINDS or data['verified'] is not True:
                fail('Подтвердите сверку пропущенной строки с оригиналом.')
            if active_version()!=job.pinned_nsi_version_id: fail('НСИ изменился. Создайте новый импорт.','nsi_changed',409)
            number=data['source_page']
            if type(number) is not int or not any(p['page']==number for p in job.diagnostics.get('pages',[])):
                fail('Укажите страницу PDF.')
            source_row=data.get('source_row')
            if source_row is not None and (type(source_row) is not int or not 1<=source_row<=999999999): fail('Некорректный номер позиции.')
            if job.rows.count()>=MAX_ROWS: fail('Превышено допустимое число строк.')
            fields=checked_fields(data,job.pinned_nsi_version_id)
            position_id=uuid_value(data['position_id'],'position_id') if data.get('position_id') else None
            if position_id:
                old=PriceItem.objects.filter(revision=job.base_revision,position_id=position_id).first()
                if not old or old.service_type!=fields['service_type'] or normalize_code(old.code)!=normalize_code(fields['code']):
                    fail('Выбранная постоянная позиция не соответствует исходной редакции.')
                if job.rows.filter(selected_position_id=position_id,status='verified').exists(): fail('Позиция уже связана с другой строкой.')
            nsi=fields.pop('nsi')
            ordinal=(job.rows.aggregate(last=Max('ordinal'))['last'] or 0)+1
            row=PriceImportRow.objects.create(price_import=job,ordinal=ordinal,source_page=number,source_row=source_row,
                selected_nsi=nsi,selected_position_id=position_id,flags=['Добавлена вручную при сверке PDF'],
                status='verified',verified_by=user,verified_at=timezone.now(),**fields)
            invalidate_page(job,number)
            job.import_revision+=1;job.save(update_fields=['diagnostics','import_revision'])
            return dict(row=row_data(row),job=import_data(job))
        return run(request,f'/api/cms/price-workspace/imports/{pk}/rows/add/',action,201)


class RetryImport(PriceView):
    def post(self,request,pk):
        def action(data,user):
            obj(data,{'operation_id','expected_revision'},['operation_id','expected_revision'])
            job=get(PriceImport,pk,True)
            if job.source_type not in PDF_KINDS or job.status!='failed' or job.import_revision!=data['expected_revision']:
                fail('Повторная обработка недоступна.','revision_conflict',409)
            if job.rows.exists(): fail('В импорте уже есть строки. Повторная обработка недоступна.')
            if active_version()!=job.pinned_nsi_version_id: fail('НСИ изменился. Создайте новый импорт.','nsi_changed',409)
            job.status='uploaded';job.attempts=0;job.progress=0;job.job_token=None;job.lease_until=None
            job.diagnostics.pop('processing_error',None)
            job.import_revision+=1;job.save()
            return import_data(job)
        return run(request,f'/api/cms/price-workspace/imports/{pk}/retry/',action)
