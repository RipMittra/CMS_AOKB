"""Lease-based local PDF processing. No OCR work inside request transactions."""
import logging
import uuid
from datetime import timedelta
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from pages.models import PriceImport, PriceImportRow
from pages.price_workspace_api import pdf_source, stage_rows
from .pdf_parser import PDF_KINDS, parse_pdf

log=logging.getLogger(__name__)
LEASE=timedelta(minutes=5)
MAX_ATTEMPTS=3

class LeaseLost(Exception):
    pass

def claim():
    now=timezone.now()
    with transaction.atomic():
        expired=PriceImport.objects.filter(source_type__in=PDF_KINDS,status='processing',lease_until__lte=now)
        expired.filter(attempts__gte=MAX_ATTEMPTS).update(status='failed',job_token=None,lease_until=None)
        job=PriceImport.objects.select_for_update(skip_locked=True).filter(source_type__in=PDF_KINDS,attempts__lt=MAX_ATTEMPTS).filter(
            Q(status='uploaded')|Q(status='processing',lease_until__lte=now)).order_by('created_at').first()
        if job is None: return None
        job.status='processing';job.job_token=uuid.uuid4();job.lease_until=now+LEASE
        job.attempts+=1;job.progress=0;job.import_revision+=1;job.save()
        return job.pk,job.job_token

def process_one():
    claimed=claim()
    if claimed is None: return False
    pk,token=claimed
    def progress(done,total):
        updated=PriceImport.objects.filter(pk=pk,job_token=token,status='processing').update(
            progress=min(99,done*100//total),lease_until=timezone.now()+LEASE)
        if not updated: raise LeaseLost()
    try:
        job=PriceImport.objects.get(pk=pk)
        raw=pdf_source(job)
        kind,rows,pages=parse_pdf(raw,progress)
        with transaction.atomic():
            job=PriceImport.objects.select_for_update().get(pk=pk)
            if job.job_token!=token or job.status!='processing': raise LeaseLost()
            staging=stage_rows(job,rows)
            if job.rows.exists(): raise ValueError('Unexpected existing staging rows')
            PriceImportRow.objects.bulk_create(staging,batch_size=500)
            job.diagnostics.update(pages=pages,parsed_rows=len(rows),matched_codes=sum(bool(r.candidate_nsi_id) for r in staging))
            job.source_type=kind;job.status='review';job.progress=100
            job.job_token=None;job.lease_until=None;job.import_revision+=1;job.save()
    except LeaseLost:
        log.warning('PDF import lease lost: %s',pk)
    except Exception:
        log.exception('PDF import failed: %s',pk)
        with transaction.atomic():
            job=PriceImport.objects.select_for_update().filter(pk=pk,job_token=token,status='processing').first()
            if job:
                job.status='failed';job.job_token=None;job.lease_until=None;job.import_revision+=1
                job.diagnostics['processing_error']='Не удалось обработать PDF. Проверьте файл и журнал обработчика.'
                job.save()
    return True
