"""Private Excel price source and conservative suggestions for a saved service."""
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from django.core.files.base import ContentFile
from .cms_api import CmsAPIView
from .cms_service import CmsError, uuid_value
from .medical_units_api import require_editor
from .models import Service, ServiceExcelSource, ServiceExcelRow
from django.db import transaction
from .price_import.parser import parse, MAX_FILE, ImportError
from nsi.services.parser import normalize_code


def title_key(value):
    return ' '.join(str(value or '').casefold().replace('ё','е').split())


class ServiceExcelPrices(CmsAPIView):
    parser_classes=[MultiPartParser]

    def get(self,request):
        require_editor(request.user)
        source=ServiceExcelSource.objects.order_by('-uploaded_at').first()
        service_id=request.query_params.get('service_id')
        service=Service.objects.select_related('nsi').filter(pk=uuid_value(service_id,'service_id')).first() if service_id else None
        if not source:return Response({'source':None,'matches':[]})
        matches=[]
        if service and service.nsi_id:
            code=normalize_code(service.nsi.code)
            title=title_key(service.nsi.name)
            for row in source.rows.filter(normalized_code=code).order_by('ordinal').values_list('record',flat=True).iterator():
                if row['amount'] is not None and not row['flags'] and normalize_code(row['code'])==code and title_key(row['title'])==title:
                    matches.append({key:row[key] for key in ('ordinal','title','code','amount','source_row','source_sheet')})
        return Response({'source':{'id':str(source.pk),'name':source.original_name,'count':source.rows.count()},'matches':matches[:100]})

    @transaction.atomic
    def post(self,request):
        require_editor(request.user)
        upload=request.FILES.get('file')
        if not upload or upload.size>MAX_FILE or len(request.FILES)!=1 or not upload.name.lower().endswith(('.xlsx','.csv')):
            raise CmsError('validation_error','Выберите Excel XLSX или CSV до 20 МиБ.')
        raw=upload.read(MAX_FILE+1)
        try:kind,rows=parse(raw,upload.name)
        except ImportError as exc:raise CmsError('validation_error',str(exc)) from exc
        source=ServiceExcelSource(original_name=upload.name[:255],uploaded_by=request.user)
        source.source_file.save(upload.name,ContentFile(raw),save=False)
        source.save()
        ServiceExcelRow.objects.bulk_create([
            ServiceExcelRow(source=source,ordinal=row['ordinal'],normalized_code=normalize_code(row['code']),
                            record={**row,'amount':str(row['amount']) if row['amount'] is not None else None})
            for row in rows],batch_size=400)
        return Response({'source':{'id':str(source.pk),'name':source.original_name,'count':len(rows)}})
