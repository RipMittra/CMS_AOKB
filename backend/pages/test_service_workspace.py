"""R4 contract tests. Run against a migrated test PostgreSQL."""
import uuid
from datetime import date
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from nsi.models import NsiDictionary, NsiDictionaryVersion, NsiMedicalService
from nsi.services.parser import OID
from .models import Service, PriceListRevision, PriceItem, PricePosition, ServicePublication

def uid(): return str(uuid.uuid4())

class ServiceWorkspaceTests(TestCase):
    def setUp(self):
        user=get_user_model().objects.create_user(username='service-workspace')
        user.groups.add(Group.objects.get_or_create(name='Editor')[0])
        self.client=APIClient(); self.client.force_authenticate(user)
        d=NsiDictionary.objects.create(oid=OID,name='НСИ')
        self.version=NsiDictionaryVersion.objects.create(dictionary=d,version='2.10',checksum='a'*64,source_file='test.csv',status='validated')
        d.active_version=self.version; d.save()
        self.nsi=NsiMedicalService.objects.create(version=self.version,external_id=1,code='A04.10.002',normalized_code='A04.10.002',name='Эхо',is_active=True)
        self.other=NsiMedicalService.objects.create(version=self.version,external_id=2,code='A05.10.006',normalized_code='A05.10.006',name='ЭКГ',is_active=True)
        revision=PriceListRevision.objects.create(title='Тест',source_url='https://aokb28.su/',valid_from=date(2000,1,1),confirmed_at=timezone.now())
        self.price=PriceItem.objects.create(revision=revision,position=PricePosition.objects.create(),service_type='medical',nsi=self.nsi,code=self.nsi.code,title='Эхо',amount=Decimal('1900.50'))
        self.base='/api/cms/services/'
    def draft(self,**changes):
        return dict(title='Исследование',content={'schemaVersion':2,'blocks':[]},**changes)
    def create(self,draft,source):
        data={'operation_id':uid(),'client_id':uid(),'draft':draft,'source':source}
        return self.client.post(self.base,data,format='json')
    def link(self):
        return {'id':uid(),'revision_id':str(self.price.revision_id),'item_id':str(self.price.pk),'variant_ids':[]}
    def test_from_nsi(self):
        a=self.create(self.draft(),{'type':'nsi','nsi_id':self.nsi.pk})
        self.assertEqual(a.status_code,201,a.data)
        self.assertEqual(a.data['draft']['nsi_id'],self.nsi.pk)
        self.assertEqual(a.data['draft']['official_title'],'Эхо')
    def test_create_from_price_and_relational_link(self):
        a=self.create(self.draft(price_links=[self.link()]),{'type':'price','item_id':str(self.price.pk)})
        self.assertEqual(a.status_code,201,a.data)
        row=Service.objects.get(pk=a.data['id'])
        self.assertEqual(row.nsi_id,self.nsi.pk)
        self.assertEqual(row.conditions,'paid')
        self.assertEqual(row.relational_price_links.get().position_id,self.price.position_id)
        self.assertEqual(len(row.price_links),1)
        self.assertFalse(ServicePublication.objects.exists())
    def test_medical_missing_nsi_rejected(self):
        a=self.create(self.draft(service_type='medical'),{'type':'manual'})
        self.assertEqual(a.status_code,400,a.data)
    def test_wrong_price_classification_rejected(self):
        a=self.create(self.draft(service_type='medical',nsi_id=self.other.pk,price_links=[self.link()]),{'type':'manual'})
        self.assertEqual(a.status_code,400,a.data)
        self.assertFalse(Service.objects.exists())
    def test_price_options_and_historical_lookup(self):
        a=self.client.get('/api/cms/service-price-options/',{'nsi_id':self.nsi.pk,'q':'А04.10.002'})
        self.assertEqual(a.status_code,200,a.data)
        self.assertEqual(a.data['items'][0]['amount'],'1900.50')
        a=self.client.get('/api/cms/service-price-options/',{'nsi_id':self.other.pk})
        self.assertEqual(a.data['items'],[])
        PriceListRevision.objects.filter(pk=self.price.revision_id).update(confirmed_at=None)
        a=self.client.get('/api/cms/service-price-options/',{'ids':str(self.price.pk)})
        self.assertFalse(a.data['items'][0]['current'])
    def test_search_pagination_and_summary(self):
        a=self.create(self.draft(price_links=[self.link()]),{'type':'price','item_id':str(self.price.pk)})
        self.assertEqual(a.status_code,201,a.data)
        Service.objects.create(title='А',slug='extra',service_type='medical',nsi=self.nsi)
        a=self.client.get(self.base,{'q':'А04.10.002','limit':1,'offset':0})
        self.assertEqual(a.data['total'],2)
        self.assertEqual(a.data['next_offset'],1)
        a=self.client.get(self.base,{'q':'А04.10.002','limit':1,'offset':1})
        self.assertEqual(a.data['items'][0]['price_summary']['min'],'1900.50')
    def test_delete_unpublished_idempotent_and_protect_history(self):
        row=Service.objects.create(title='Draft',slug='draft')
        body=dict(operation_id=uid(),expected_revision=1)
        path=self.base+str(row.pk)+'/'
        self.assertEqual(self.client.delete(path,body,format='json').status_code,200)
        self.assertEqual(self.client.delete(path,body,format='json').status_code,200)
        row=Service.objects.create(title='Published',slug='published')
        ServicePublication.objects.create(service=row,title=row.title,slug=row.slug,source_revision=1,published_at=timezone.now(),is_active=False)
        self.assertEqual(self.client.delete(self.base+str(row.pk)+'/',dict(operation_id=uid(),expected_revision=1),format='json').status_code,409)
    def test_legacy_draft_update_preserved(self):
        row=Service.objects.create(title='Old',slug='old')
        a=self.client.patch(self.base+str(row.pk)+'/',dict(operation_id=uid(),expected_revision=1,changes={'summary':'Новый текст'}),format='json')
        self.assertEqual(a.status_code,200,a.data)
        self.assertIsNone(a.data['draft']['service_type'])
    def test_paid_readiness_requires_price(self):
        a=self.create(self.draft(service_type='medical',nsi_id=self.nsi.pk,conditions='paid'),{'type':'manual'})
        self.assertEqual(a.status_code,201,a.data)
        a=self.client.get(self.base+a.data['id']+'/readiness/')
        self.assertEqual(a.status_code,200,a.data)
        self.assertFalse(next(x['ok'] for x in a.data['checks'] if x['code']=='prices'))
    def test_source_can_fill_title_and_price_link(self):
        a=self.create({'content':{'schemaVersion':2,'blocks':[]}}, {'type':'price','item_id':str(self.price.pk)})
        self.assertEqual(a.status_code,201,a.data)
        self.assertEqual(a.data['draft']['title'],'Эхо')
        self.assertEqual(a.data['draft']['price_links'][0]['item_id'],str(self.price.pk))
