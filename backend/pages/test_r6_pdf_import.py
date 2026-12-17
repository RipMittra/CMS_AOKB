"""PostgreSQL/API tests for the R6 transition; run only on a test database."""
import tempfile
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient
from nsi.models import NsiDictionary,NsiDictionaryVersion,NsiMedicalService
from nsi.services.parser import OID
from .models import PriceImport,PriceImportRow,PriceItem,MediaAsset
from .price_import.test_pdf_parser import sample_pdf
from .price_import.worker import process_one,claim


class PdfImportTests(TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        for model in (PriceImport,MediaAsset):
            field=model._meta.get_field('source_file' if model is PriceImport else 'file')
            self.addCleanup(setattr,field,'storage',field.storage)
            field.storage=FileSystemStorage(location=self.temp.name)
        self.user=get_user_model().objects.create_user(username='r6-admin')
        self.user.groups.add(Group.objects.get_or_create(name='Administrator')[0])
        self.client=APIClient()
        self.client.force_authenticate(self.user)
        self.base='/api/cms/price-workspace/'
        dictionary=NsiDictionary.objects.create(oid=OID,name='НСИ')
        self.version=NsiDictionaryVersion.objects.create(dictionary=dictionary,version='2.10',checksum='a'*64,source_file='test.csv',status='validated')
        dictionary.active_version=self.version;dictionary.save()
        self.nsi=NsiMedicalService.objects.create(version=self.version,external_id=123,code='A04.10.002',
            normalized_code='A04.10.002',name='Echo',is_active=True)
        self.raw=sample_pdf()

    def post(self,path,**data):
        data.setdefault('operation_id',str(uuid.uuid4()))
        return self.client.post(self.base+path,data,format='json')

    def upload(self,document=None):
        data={'file':SimpleUploadedFile('price.pdf',self.raw,content_type='application/pdf')}
        if document: data['document_id']=str(document.pk)
        response=self.client.post(self.base+'imports/',data,format='multipart')
        self.assertIn(response.status_code,(200,201),response.data)
        return PriceImport.objects.get(pk=response.data['id'])

    def document(self,raw=None):
        raw=self.raw if raw is None else raw
        doc=MediaAsset(original_name='price.pdf',mime_type='application/pdf',size=len(raw),width=0,height=0)
        doc.file.save('price.pdf',ContentFile(raw),save=False);doc.save()
        return doc

    def review(self,job,row):
        resp=self.post('import-rows/'+str(row.pk)+'/review/',expected_revision=job.import_revision,
            row_revision=row.row_revision,action='verify',verified=True,service_type='nonmedical',nsi_id=None,
            title=row.title or 'Example',code='TEST-'+str(row.ordinal),unit='',amount='1900.50')
        self.assertEqual(resp.status_code,200,resp.data)
        job.refresh_from_db()

    def test_queue_and_idempotent_upload(self):
        job=self.upload()
        self.assertEqual(job.status,'uploaded')
        self.assertFalse(job.rows.exists())
        self.assertEqual(self.upload().pk,job.pk)
        self.assertTrue(process_one())
        job.refresh_from_db()
        self.assertEqual(job.status,'review')
        self.assertEqual(job.rows.count(),2)
        self.assertEqual(job.progress,100)
        self.assertFalse(job.diagnostics['pages'][0]['reviewed'])
        self.assertFalse(PriceItem.objects.exists())
        self.assertFalse(process_one())

    def test_page_and_fragment_access(self):
        job=self.upload();process_one()
        row=job.rows.first()
        for path in (f'imports/{job.pk}/pages/1/',f'import-rows/{row.pk}/preview/'):
            response=self.client.get(self.base+path)
            self.assertEqual(response.status_code,200)
            self.assertEqual(response['Content-Type'],'image/png')
            self.assertEqual(response['Cache-Control'],'private, no-store')
            self.assertEqual(response.content[:8],b'\x89PNG\r\n\x1a\n')
            self.assertIn(APIClient().get(self.base+path).status_code,(401,403))

    def test_batch_is_forbidden_and_page_requires_review(self):
        job=self.upload();process_one();job.refresh_from_db()
        row=job.rows.first()
        response=self.post(f'imports/{job.pk}/verify-batch/',expected_revision=job.import_revision,
            verified=True,rows=[{'id':str(row.pk),'row_revision':row.row_revision}])
        self.assertEqual(response.status_code,400,response.data)
        response=self.post(f'imports/{job.pk}/pages/1/verify/',expected_revision=job.import_revision,verified=True)
        self.assertEqual(response.status_code,400,response.data)

    def test_commit_requires_pages_and_same_pdf(self):
        doc=self.document()
        job=self.upload();process_one();job.refresh_from_db()
        for row in job.rows.all():self.review(job,row)
        body=dict(verified=True,title='Прайс',source_url='https://aokb28.su/',document_id=doc.pk,valid_from='2026-01-01')
        response=self.post(f'imports/{job.pk}/commit/',expected_revision=job.import_revision,**body)
        self.assertEqual(response.status_code,400,response.data)
        response=self.post(f'imports/{job.pk}/pages/1/verify/',expected_revision=job.import_revision,verified=True)
        self.assertEqual(response.status_code,200,response.data);job.refresh_from_db()
        wrong=self.document(self.raw+b'\n% different')
        response=self.post(f'imports/{job.pk}/commit/',expected_revision=job.import_revision,**{**body,'document_id':wrong.pk})
        self.assertEqual(response.status_code,400,response.data)
        response=self.post(f'imports/{job.pk}/commit/',expected_revision=job.import_revision,**body)
        self.assertEqual(response.status_code,201,response.data)
        self.assertEqual(PriceItem.objects.count(),2)
        self.assertFalse(response.data['revision']['confirmed'])

    def test_missing_row_invalidates_page(self):
        job=self.upload();process_one();job.refresh_from_db()
        for row in job.rows.all():self.review(job,row)
        response=self.post(f'imports/{job.pk}/pages/1/verify/',expected_revision=job.import_revision,verified=True)
        self.assertEqual(response.status_code,200,response.data);job.refresh_from_db()
        response=self.post(f'imports/{job.pk}/rows/add/',expected_revision=job.import_revision,verified=True,
            source_page=1,source_row=3,service_type='medical',nsi_id=self.nsi.pk,title='Echo missing',amount='100.00',unit='')
        self.assertEqual(response.status_code,201,response.data);job.refresh_from_db()
        self.assertFalse(job.diagnostics['pages'][0]['reviewed'])
        self.assertEqual(job.rows.count(),3)
        self.assertEqual(job.rows.last().source_row,3)

    def test_expired_lease_is_reclaimed(self):
        job=self.upload();pk,token=claim()
        self.assertEqual(pk,job.pk)
        self.assertIsNone(claim())
        PriceImport.objects.filter(pk=pk).update(lease_until=timezone.now()-timedelta(seconds=1))
        reclaimed,new_token=claim()
        self.assertEqual(reclaimed,pk)
        self.assertNotEqual(token,new_token)
