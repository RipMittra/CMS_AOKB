from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.files.base import ContentFile
from django.test import override_settings
from django.db import transaction
from django.utils import timezone
from datetime import date
import uuid
from nsi.models import NsiDictionary,NsiDictionaryVersion,NsiMedicalService
from nsi.services.parser import OID
from .models import PriceListRevision,PriceItem,PriceImport,PriceImportRow

def uid():return str(uuid.uuid4())

class PriceWorkspaceTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='price-admin')
        self.user.groups.add(Group.objects.get_or_create(name='Administrator')[0])
        self.client=APIClient();self.client.force_authenticate(self.user)
        self.base='/api/cms/price-workspace/'
        d=NsiDictionary.objects.create(oid=OID,name='НСИ')
        self.version=NsiDictionaryVersion.objects.create(dictionary=d,version='2.10',checksum='a'*64,source_file='test.csv',status='validated')
        self.nsi=NsiMedicalService.objects.create(version=self.version,external_id=123,code='A04.10.002',normalized_code='A04.10.002',name='Эхо',is_active=True)
    def post(self,path,**data):
        data.setdefault('operation_id',uid());return self.client.post(self.base+path,data,format='json')
    def revision(self):
        r=self.post('revisions/',title='Тест',source_url='https://aokb28.su/',valid_from='2026-01-01')
        self.assertEqual(r.status_code,201,r.data);return r.data
    def add(self,r,**data):
        return self.post('revisions/'+r['id']+'/items/',expected_revision=r['draft_revision'],**data)
    def test_medical_add_replay_and_conflict(self):
        r=self.revision()
        data=dict(service_type='medical',nsi_id=self.nsi.pk,title='Эхо',amount='1900.50',operation_id=uid())
        a=self.add(r,**data);self.assertEqual(a.status_code,201,a.data)
        self.assertEqual(a.data['item']['code'],self.nsi.code)
        self.assertEqual(a.data['item']['amount'],'1900.50')
        self.assertEqual(self.add(r,**data).status_code,201)
        self.assertEqual(PriceItem.objects.count(),1)
        data['operation_id']=uid()
        self.assertEqual(self.add(r,**data).status_code,409)
    def test_nonmedical_and_validation(self):
        r=self.revision()
        self.assertEqual(self.add(r,service_type='medical',title='Тест',amount='1').status_code,400)
        self.assertEqual(self.add(r,service_type='nonmedical',nsi_id=self.nsi.pk,title='Тест',amount='1',code='X').status_code,400)
        a=self.add(r,service_type='nonmedical',title='Копия',amount='10',code='COPY')
        self.assertEqual(a.status_code,201,a.data)
        r=a.data['revision'];pk=a.data['item']['id']
        resp=self.client.delete(self.base+'items/'+pk+'/',{'operation_id':uid(),'expected_revision':r['draft_revision']},format='json')
        self.assertEqual(resp.status_code,200,resp.data);self.assertFalse(PriceItem.objects.exists())
    def test_confirmed_immutable(self):
        r=self.revision()
        PriceListRevision.objects.filter(pk=r['id']).update(confirmed_at=timezone.now())
        self.assertEqual(self.add(r,service_type='nonmedical',title='Копия',code='X',amount='10').status_code,409)
    def test_confirm_requires_document(self):
        r=self.revision()
        a=self.add(r,service_type='medical',nsi_id=self.nsi.pk,title='Эхо',amount='1')
        self.assertEqual(a.status_code,201,a.data)
        resp=self.post('revisions/'+r['id']+'/confirm/',expected_revision=a.data['revision']['draft_revision'],verified=True)
        self.assertEqual(resp.status_code,400,resp.data)
        self.assertIsNone(PriceListRevision.objects.get(pk=r['id']).confirmed_at)
    def test_paged_items(self):
        r=self.revision();a=self.add(r,service_type='medical',nsi_id=self.nsi.pk,title='Эхо',amount='1')
        self.assertEqual(a.status_code,201,a.data)
        resp=self.client.get(self.base+'revisions/'+r['id']+'/items/?q=А04.10.002&limit=1')
        self.assertEqual(resp.status_code,200,resp.data);self.assertEqual(resp.data['total'],1)
    def test_import_review_and_commit(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp, override_settings(CMS_PRIVATE_SOURCE_ROOT=tmp):
            # R1 storage is instantiated at model initialization; swap it for this test.
            from django.core.files.storage import FileSystemStorage
            field=PriceImport._meta.get_field('source_file');previous=field.storage
            field.storage=FileSystemStorage(location=tmp)
            try:
                raw='Код;Название;Цена\nA04.10.002;Эхо;1900,50\n'.encode()
                upload=lambda:SimpleUploadedFile('price.csv',raw)
                a=self.client.post(self.base+'imports/',{'file':upload()},format='multipart')
                self.assertEqual(a.status_code,201,a.data);job=a.data
                repeat=self.client.post(self.base+'imports/',{'file':upload()},format='multipart')
                self.assertEqual(repeat.status_code,200,repeat.data);self.assertEqual(PriceImport.objects.count(),1)
                row=PriceImportRow.objects.get(price_import_id=job['id'])
                body=dict(expected_revision=job['import_revision'],row_revision=row.row_revision,action='verify',verified=True,
                          code='A04.10.002',title='Эхо',amount='1900.50')
                self.assertIsNone(PriceImport.objects.get(pk=job['id']).pinned_nsi_version_id)
                a=self.post('import-rows/'+str(row.pk)+'/review/',**body)
                self.assertEqual(a.status_code,200,a.data)
                resp=self.post('imports/'+job['id']+'/commit/',expected_revision=a.data['job']['import_revision'],
                               verified=True,title='Импорт',source_url='https://aokb28.su/')
                self.assertEqual(resp.status_code,201,resp.data)
                self.assertFalse(resp.data['revision']['confirmed'])
                self.assertEqual(PriceItem.objects.get().amount.__str__(),'1900.50')
            finally:field.storage=previous

    def test_confirm_fingerprint_and_overlap(self):
        import tempfile
        from django.core.files.storage import FileSystemStorage
        from .models import MediaAsset
        with tempfile.TemporaryDirectory() as tmp:
            field=MediaAsset._meta.get_field('file');previous=field.storage
            field.storage=FileSystemStorage(location=tmp)
            try:
                doc=MediaAsset(original_name='test.pdf',mime_type='application/pdf',size=15,width=0,height=0)
                doc.file.save('test.pdf',ContentFile(b'%PDF-1.4\\n%%EOF'),save=False);doc.save()
                r=self.revision()
                meta=dict(operation_id=uid(),expected_revision=r['draft_revision'],title='Test',
                          source_url='https://aokb28.su/',valid_from='2026-01-01',document_id=doc.pk)
                resp=self.client.patch(self.base+'revisions/'+r['id']+'/',meta,format='json')
                self.assertEqual(resp.status_code,200,resp.data);r=resp.data
                a=self.add(r,service_type='nonmedical',title='Копия',code='X',amount='10')
                self.assertEqual(a.status_code,201,a.data);r=a.data['revision']
                path='revisions/'+r['id']+'/confirm/'
                token=self.client.get(self.base+path)
                self.assertEqual(token.status_code,200,token.data)
                resp=self.post(path,expected_revision=r['draft_revision'],verified=True,review_fingerprint='wrong')
                self.assertEqual(resp.status_code,409,resp.data)
                other=PriceListRevision.objects.create(title='Old',source_url='https://aokb28.su/',
                    valid_from=date(2025,1,1),confirmed_at=timezone.now())
                resp=self.post(path,expected_revision=r['draft_revision'],verified=True,review_fingerprint=token.data['review_fingerprint'])
                self.assertEqual(resp.status_code,409,resp.data)
                other.delete()
                resp=self.post(path,expected_revision=r['draft_revision'],verified=True,review_fingerprint=token.data['review_fingerprint'])
                self.assertEqual(resp.status_code,200,resp.data);self.assertTrue(resp.data['confirmed'])
            finally:field.storage=previous
