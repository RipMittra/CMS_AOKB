"""R5 integration checks: run on a migrated, isolated PostgreSQL."""
import uuid
from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from .models import (Service, ServicePublication, ServicePublicationPriceLink,
                     PriceListRevision, PriceItem, PricePosition, PriceRevisionSupersession,
                     MediaAsset, ServiceCategory, ServiceLocation)
from .price_resolver import effective_revision, local_today, price_context, price_view
from nsi.models import NsiDictionary,NsiDictionaryVersion,NsiMedicalService
from nsi.services.parser import OID

class PublicPriceTests(TestCase):
    def setUp(self):
        self.today=local_today()
        self.user=get_user_model().objects.create_user(username='r5-admin')
        self.user.groups.add(Group.objects.get_or_create(name='Administrator')[0])
        dictionary=NsiDictionary.objects.create(oid=OID,name='НСИ')
        version=NsiDictionaryVersion.objects.create(dictionary=dictionary,version='2.10',
            checksum='a'*64,source_file='test.csv',status='validated')
        dictionary.active_version=version;dictionary.save()
        self.nsi=NsiMedicalService.objects.create(version=version,external_id=123,code='A04.10.002',
            normalized_code='A04.10.002',name='Эхо',is_active=True)
        self.position=PricePosition.objects.create()
        self.old=self.revision('Old',self.today-timedelta(days=10),self.today-timedelta(days=1))
        self.new=self.revision('New',self.today,None)
        self.item(self.old,'100')
        self.item(self.new,'200')
        self.service=Service.objects.create(title='Draft private',slug='echo',service_type='medical',
            nsi=self.nsi,conditions='both')
        self.pub=ServicePublication.objects.create(service=self.service,title='Public echo',slug='echo',
            source_revision=1,published_at=timezone.now(),price_schema_version=2,service_type='medical',
            published_nsi=self.nsi,published_code=self.nsi.code,conditions='both',
            content={'schemaVersion':2,'blocks':[{'id':'heading','type':'heading','data':{'text':'Public echo','level':'h1'},'style':{},'responsive':{}}]})
        ServicePublicationPriceLink.objects.create(publication=self.pub,position=self.position,
            frozen_variant_labels=['Published variant'])
        self.client=APIClient()

    def revision(self,title,start,end,confirmed=True):
        return PriceListRevision.objects.create(title=title,valid_from=start,valid_until=end,
            source_url='https://aokb28.su/',confirmed_at=timezone.now() if confirmed else None)

    def item(self,revision,amount,position=None):
        return PriceItem.objects.create(revision=revision,position=position or self.position,
            service_type='medical',nsi=self.nsi,code=self.nsi.code,title='Эхо',amount=Decimal(amount))

    def catalog(self,**params):
        response=self.client.get('/api/public/services/',params)
        self.assertEqual(response.status_code,200,response.data)
        return response.data

    def page(self):
        response=self.client.get('/api/public/pages/resolve/',{'path':'/services/echo/'})
        self.assertEqual(response.status_code,200,response.data)
        return response.data

    def test_change_price_without_republication(self):
        r,items,day=price_context([self.pub],self.today-timedelta(days=1))
        self.assertEqual(price_view(self.pub,r,items,day)[0][0]['amount'],'100.00')
        self.assertEqual(self.catalog()['items'][0]['prices'][0]['amount'],'200.00')
        self.assertIn('200.00',str(self.page()['content']))
        self.assertEqual(self.page()['publication_version'],1)
        self.assertNotIn('Draft private',str(self.page()))

    def test_draft_links_do_not_leak(self):
        other=PricePosition.objects.create()
        item=self.item(self.new,'999',other)
        self.service.price_links=[dict(id=str(uuid.uuid4()),item_id=str(item.pk),
            revision_id=str(self.new.pk),variant_ids=[])]
        self.service.save()
        self.assertEqual(self.catalog()['items'][0]['prices'][0]['amount'],'200.00')
        self.assertNotIn('999.00',str(self.page()))

    def test_draft_revision_not_visible(self):
        future=self.revision('Unconfirmed',self.today,None,False)
        self.item(future,'999')
        self.assertEqual(self.catalog()['items'][0]['prices'][0]['amount'],'200.00')

    def test_missing_position(self):
        PriceItem.objects.filter(revision=self.new).delete()
        row=self.catalog()['items'][0]
        self.assertFalse(row['prices']);self.assertTrue(row['price_missing'])
        self.assertIn('price-needs-review',str(self.page()['content']))

    def test_ambiguous_revision_fails_closed(self):
        self.revision('Overlap',self.today,None)
        self.assertIsNone(effective_revision(self.today))
        self.assertFalse(self.catalog()['items'][0]['prices'])
        self.assertIn('price-needs-review',str(self.page()['content']))

    def test_filter_code_and_conditions(self):
        self.assertEqual(self.catalog(q='А04.10.002',conditions='oms')['total'],1)
        self.assertEqual(self.catalog(q='A04.10.002',conditions='paid')['total'],1)
        self.pub.conditions='oms';self.pub.save(update_fields=['conditions'])
        self.assertEqual(self.catalog(conditions='paid')['total'],0)
        self.assertFalse(self.catalog(conditions='oms')['items'][0]['prices'])

    def test_supersession_never_reactivates_old_revision(self):
        self.old.valid_until=None;self.old.save(update_fields=['valid_until'])
        self.new.valid_until=self.today;self.new.save(update_fields=['valid_until'])
        doc=MediaAsset.objects.create(file='images/test.pdf',original_name='test.pdf',
            mime_type='application/pdf',size=10,width=0,height=0)
        PriceRevisionSupersession.objects.create(previous=self.old,next=self.new,effective_from=self.today,
            source_document=doc,source_sha256='a'*64,actor=self.user)
        self.assertEqual(effective_revision(self.today-timedelta(days=1)).pk,self.old.pk)
        self.assertEqual(effective_revision(self.today).pk,self.new.pk)
        self.assertIsNone(effective_revision(self.today+timedelta(days=1)))

    def test_old_static_prices_hidden_on_managed_revision(self):
        self.new.document_sha256='a'*64;self.new.save(update_fields=['document_sha256'])
        self.pub.price_schema_version=1
        self.pub.price_validity={'old-price':{'from':self.today.isoformat(),'until':None}}
        self.pub.content['blocks'].append({'id':'old-price','type':'text','data':{'title':'Old price','description':'100.00 ₽'},'style':{},'responsive':{}})
        self.pub.save()
        row=self.catalog()['items'][0]
        self.assertFalse(row['prices']);self.assertTrue(row['price_missing'])
        self.assertNotIn('100.00',str(self.page()['content']))

    def test_unpublish(self):
        self.pub.is_active=False;self.pub.save(update_fields=['is_active'])
        self.assertEqual(self.catalog()['total'],0)
        self.assertEqual(self.client.get('/api/public/pages/resolve/',{'path':'/services/echo/'}).status_code,404)

    def test_explicit_replacement_api(self):
        # Confirm a draft with the same stable identity, without editing the old confirmed dates.
        import tempfile
        from django.core.files.base import ContentFile
        from django.core.files.storage import FileSystemStorage
        field=MediaAsset._meta.get_field('file');previous_storage=field.storage
        with tempfile.TemporaryDirectory() as tmp:
            field.storage=FileSystemStorage(location=tmp)
            try:
                doc=MediaAsset(original_name='approved.pdf',mime_type='application/pdf',size=15,width=0,height=0)
                doc.file.save('approved.pdf',ContentFile(b'%PDF-1.4\\n%%EOF'),save=False);doc.save()
                upcoming=self.revision('Upcoming',self.today+timedelta(days=1),None,False)
                upcoming.document=doc;upcoming.save(update_fields=['document'])
                self.item(upcoming,'300')
                self.client.force_authenticate(self.user)
                path=f'/api/cms/price-workspace/revisions/{upcoming.pk}/confirm/'
                review=self.client.get(path)
                self.assertEqual(review.status_code,200,review.data)
                self.assertEqual(review.data['replacement']['id'],str(self.new.pk))
                payload=dict(expected_revision=upcoming.draft_revision,verified=True,
                    review_fingerprint=review.data['review_fingerprint'])
                rejected=self.client.post(path,dict(payload,operation_id=str(uuid.uuid4())),format='json')
                self.assertEqual(rejected.status_code,409,rejected.data)
                accepted=self.client.post(path,dict(payload,operation_id=str(uuid.uuid4()),supersedes_id=str(self.new.pk)),format='json')
                self.assertEqual(accepted.status_code,200,accepted.data)
                self.new.refresh_from_db()
                self.assertIsNone(self.new.valid_until)
                self.assertEqual(effective_revision(self.today+timedelta(days=1)).pk,upcoming.pk)
            finally:field.storage=previous_storage

    def test_publication_creates_frozen_links(self):
        self.pub.delete()
        self.service.summary='Public description'
        self.service.sources=[{'url':'https://aokb28.su/','checked_at':timezone.now().isoformat()}]
        item=PriceItem.objects.get(revision=self.new)
        self.service.price_links=[dict(id=str(uuid.uuid4()),revision_id=str(self.new.pk),
            item_id=str(item.pk),variant_ids=[])]
        self.service.save()
        self.service.categories.add(ServiceCategory.objects.create(title='Diagnosis',slug='diagnosis'))
        ServiceLocation.objects.create(service=self.service,unit_label='Room',address='Test address')
        self.client.force_authenticate(self.user)
        path=f'/api/cms/services/{self.service.pk}/'
        review=self.client.get(path+'readiness/')
        self.assertEqual(review.status_code,200,review.data)
        self.assertTrue(review.data['checks_passed'],review.data)
        response=self.client.post(path+'publish/',dict(operation_id=str(uuid.uuid4()),
            expected_revision=1,expected_publication_version=0,
            review_fingerprint=review.data['review_fingerprint']),format='json')
        self.assertEqual(response.status_code,200,response.data)
        pub=ServicePublication.objects.get(service=self.service)
        self.assertEqual(pub.price_schema_version,2)
        self.assertEqual(pub.relational_price_links.get().position_id,self.position.pk)
        self.assertFalse(pub.price_validity)
