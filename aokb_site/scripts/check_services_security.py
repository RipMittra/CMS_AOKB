"""Targeted security checks: in-memory SQLite only, never the configured DB."""
import os, sys, uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
from django.conf import settings
settings.DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':':memory:'}}
settings.ALLOWED_HOSTS=['testserver']
import django
django.setup()
from django.core.management import call_command
call_command('migrate',verbosity=0,interactive=False)
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIRequestFactory, force_authenticate, APIClient
from pages.services_api import Services, ServiceDetail
from pages.models import Service, ServiceVariant, PagePublication
factory=APIRequestFactory()
def account(name,role):
    user=get_user_model().objects.create_user(name)
    user.groups.add(Group.objects.get_or_create(name=role)[0]);return user
editor=account('security-editor','Editor');author=account('security-author','Author')
def request(view,method,data,user=editor,pk=None):
    req=getattr(factory,method)('/api/cms/services/',data,format='json')
    if user is not None:force_authenticate(req,user=user)
    return view.as_view()(req,**({'pk':pk} if pk else {}))
def payload():
    return {'operation_id':str(uuid.uuid4()),'client_id':str(uuid.uuid4()),'draft':{'title':'Security-only','slug':'security-only','content':{'schemaVersion':2,'blocks':[]}}}
for user,expected in [(None,401),(author,403)]:
    r=request(Services,'post',payload(),user);assert r.status_code==expected,(r.status_code,r.data)
assert Service.objects.count()==0
client=APIClient(enforce_csrf_checks=True);client.force_login(editor)
csrf=client.post('/api/cms/services/',payload(),format='json')
assert csrf.status_code==403 and csrf.json()['error']['code']=='csrf_failed'
p=payload();r=request(Services,'post',p);assert r.status_code==201,r.data
pk=r.data['id'];assert request(Services,'post',p).status_code==200
assert Service.objects.count()==1
assert request(Services,'post',{**p,'draft':{**p['draft'],'title':'Different'}}).status_code==409
patch={'operation_id':str(uuid.uuid4()),'expected_revision':1,'changes':{'summary':'Security check'}}
r=request(ServiceDetail,'patch',patch,pk=pk);assert r.status_code==200,r.data
assert request(ServiceDetail,'patch',patch,pk=pk).data['draft_revision']==2
assert request(ServiceDetail,'patch',{**patch,'operation_id':str(uuid.uuid4())},pk=pk).status_code==409
for changes in [{'published_snapshot':{}},{'conditions':'invented'},{'referral_required':1},{'instructions':[{}]},{'price_links':[{}]}]:
    bad={'operation_id':str(uuid.uuid4()),'expected_revision':2,'changes':changes}
    r=request(ServiceDetail,'patch',bad,pk=pk);assert r.status_code==400,(changes,r.data)
assert Service.objects.get(pk=pk).draft_revision==2
foreign=Service.objects.create(title='Other',slug='other')
variant=ServiceVariant.objects.create(service=foreign,title='Foreign variant')
bad={'operation_id':str(uuid.uuid4()),'expected_revision':2,'changes':{'variants':[{'id':str(variant.id),'title':'Hijacked'}]}}
assert request(ServiceDetail,'patch',bad,pk=pk).status_code==400
variant.refresh_from_db();assert variant.service_id==foreign.id and variant.title=='Foreign variant'
assert PagePublication.objects.count()==0
print('Security OK: roles, CSRF, replay, mismatch, conflicts, protected fields, rollback, foreign child. In-memory DB only.')

from pages.public_services_api import PublicServices
from pages.models import ServicePublication
from django.utils import timezone
public_view=PublicServices.as_view()
assert public_view(factory.get('/api/public/services/')).data['items']==[]
ServicePublication.objects.create(service_id=pk,title='Public title',slug='public-service',summary='Public summary',
    categories=[{'id':'category','title':'Public category','review_note':'PRIVATE'}],source_revision=2,published_at=timezone.now())
ServicePublication.objects.create(service=foreign,title='Hidden title',slug='hidden-service',source_revision=1,published_at=timezone.now(),is_active=False)
r=public_view(factory.get('/api/public/services/'))
assert len(r.data['items'])==1 and r.data['items'][0]['title']=='Public title'
assert r.data['items'][0]['categories']==[{'id':'category','title':'Public category'}]
assert 'PRIVATE' not in str(r.data) and 'draft_revision' not in str(r.data)
assert public_view(factory.get('/api/public/services/',{'q':'Security-only'})).data['items']==[]
assert public_view(factory.get('/api/public/services/',{'offset':'-1'})).status_code==400
from pages.page_document import normalize_document
import json
document=json.loads((Path(__file__).resolve().parents[2]/'output/services/services-overview.json').read_text(encoding='utf-8'))
normalize_document(document)
for invalid in [
    {'schemaVersion':1,'blocks':[{'id':'a','type':'serviceCatalog','settings':{'source':'draft_services'}}]},
    {'schemaVersion':1,'blocks':[{'id':'a','type':'serviceCatalog','settings':{}},{'id':'b','type':'serviceCatalog','settings':{}}]},
]:
    try:normalize_document(invalid)
    except ValueError:pass
    else:raise AssertionError('Unsafe catalog document accepted')
print('Public catalog security OK: draft/inactive exclusion, DTO allowlist, bounds and server acceptance of exported JSON; memory DB only.')


# Read-only private preview must not write drafts/publications or expose hidden contacts.
from pages.service_readiness import ServiceReadiness, ServiceLinkOptions
from pages.models import Page, CmsOperation, ServiceLocation, ServiceCategory
from django.core import serializers
for view,kwargs in [(ServiceReadiness,{'pk':pk}),(ServiceLinkOptions,{})]:
    for user,expected in [(None,401),(author,403)]:
        response=request(view,'get',{},user,**kwargs)
        assert response.status_code==expected,(response.status_code,response.data)
page=Page.objects.create(title='Contacts security fixture',slug='contacts')
contact_document={'schemaVersion':2,'blocks':[
    {'id':'visible','type':'contactDirectory','data':{'entries':[{'id':'visible-entry','name':'Public contact'}]},'style':{}},
    {'id':'hidden','type':'contactDirectory','hidden':True,'data':{'entries':[{'id':'hidden-entry','name':'PRIVATE hidden'}]},'style':{}},
    {'id':'parent','type':'section','hidden':True,'data':{},'style':{},'children':[
        {'id':'hidden-child','type':'contactDirectory','data':{'entries':[{'id':'nested','name':'PRIVATE nested'}]},'style':{}}]},
]}
publication=PagePublication.objects.create(page=page,title='Contacts',path='/contacts/',content=contact_document,source_revision=1,published_at=timezone.now())
models=[Service,ServiceVariant,ServiceLocation,ServiceCategory,ServicePublication,Page,PagePublication,CmsOperation]
def stored_state():return [serializers.serialize('json',model.objects.order_by('pk')) for model in models]
before=stored_state()
r=request(ServiceReadiness,'get',{},pk=pk)
assert r.status_code==200,r.data
assert r.data['publication_enabled'] is False and r.data['checks_passed'] is False
assert r.data['draft_revision']==2
normalize_document(r.data['preview'])
options=request(ServiceLinkOptions,'get',{})
assert options.status_code==200 and len(options.data['contacts'])==1
assert options.data['contacts'][0]['label']=='Public contact'
assert 'PRIVATE' not in str(options.data)
assert options.data['contacts'][0]['reference']['publication_version']==publication.publication_version
assert stored_state()==before,'Read-only preview mutated database'
assert request(ServiceReadiness,'get',{},pk=uuid.uuid4()).status_code==404
assert request(ServiceReadiness,'post',{},pk=pk).status_code==405
from pages.contact_link_helpers import contact_fragment
assert contact_fragment('ab','c')!=contact_fragment('a','bc')
assert contact_fragment('б/#','⚕')=='contact-431-2f-23--2695'
print('Private preview security OK: access roles, hidden contacts excluded, current published references, no database writes, no publish command; memory DB only.')

# A complete basic preview still has no publication action; paid service remains blocked.
from pages.models import MedicalCenter, MedicalDepartment
center=MedicalCenter.objects.create(title='Draft center',slug='preview-center')
department=MedicalDepartment.objects.create(center=center,title='PRIVATE draft department',slug='preview-department',published_revision=1,published_snapshot={'title':'Published department'},published_at=timezone.now())
ready=Service.objects.create(title='Preview only',slug='preview-only',summary='Summary',content={'schemaVersion':2,'blocks':[{'id':'body','type':'text','data':{'description':'Description'},'style':{}}]},conditions='oms',referral_required=True,sources=[{'url':'https://aokb28.su/','checked_at':timezone.now().isoformat(),'note':'Verified fixture only'}])
category=ServiceCategory.objects.create(title='Direction',slug='preview-category');ready.categories.add(category)
ready.instructions=[{'id':str(uuid.uuid4()),'title':'Preparation fixture','url':'https://aokb28.su/preparation/','summary':'Verified fixture only','variant_ids':[],'checked_at':timezone.now().isoformat()}]
ready.save(update_fields=['instructions'])
ServiceLocation.objects.create(service=ready,department=department,address='Verified fixture address',contact_ref=options.data['contacts'][0]['reference'])
models.extend([MedicalCenter,MedicalDepartment]);before=stored_state()
r=request(ServiceReadiness,'get',{},pk=ready.id);assert r.status_code==200,r.data
assert r.data['checks_passed'] is True and r.data['publication_enabled'] is True
assert 'Published department' in str(r.data['preview']) and 'PRIVATE' not in str(r.data['preview'])
assert r.headers['Cache-Control']=='private, no-store'
normalize_document(r.data['preview'])
assert stored_state()==before
options=request(ServiceLinkOptions,'get',{})
assert options.data['departments']==[{'id':str(department.id),'title':'Published department'}]
ready.conditions='paid';ready.save(update_fields=['conditions'])
r=request(ServiceReadiness,'get',{},pk=ready.id)
assert r.data['checks_passed'] is False and any(c['code']=='prices' and not c['ok'] for c in r.data['checks'])
assert not ServicePublication.objects.filter(service=ready).exists()
print('Preview isolation OK: published department title, private/no-store, no public snapshot created; paid readiness stays incomplete.')

from pages.service_validation import normalize_service
base={'title':'Instructions','slug':'instructions','content':{'schemaVersion':2,'blocks':[]},'instructions':ready.instructions}
assert normalize_service(base)['instructions']==ready.instructions
instruction_request=payload();instruction_request['draft']['slug']='instruction-roundtrip';instruction_request['draft']['instructions']=ready.instructions
created=request(Services,'post',instruction_request)
assert created.status_code==201,created.data
assert created.data['draft']['instructions']==ready.instructions
read=request(ServiceDetail,'get',{},pk=created.data['id'])
assert read.data['draft']['instructions']==ready.instructions
repeat=request(Services,'post',instruction_request)
assert repeat.data==created.data
import copy
for change in [{'url':'javascript:alert(1)'},{'url':'https://aokb28.su.evil.test/file'},
               {'variant_ids':[str(uuid.uuid4())]},{'checked_at':'invalid'}, {'unexpected':True}]:
    invalid=copy.deepcopy(base);invalid['instructions'][0].update(change)
    try:normalize_service(invalid)
    except ValueError:pass
    else:raise AssertionError('Unsafe instruction accepted')
draft=copy.deepcopy(base);draft['instructions'][0]['checked_at']=None
ready.instructions=draft['instructions'];ready.save(update_fields=['instructions'])
r=request(ServiceReadiness,'get',{},pk=ready.id)
assert 'Preparation fixture' not in str(r.data['preview'])
assert any(c['code']=='instruction_1' and not c['ok'] for c in r.data['checks'])
print('Instructions security OK: URL origins, variant ownership, dates, field allowlist, unverified preview exclusion.')

# Price commands: editor roles, immutable revisions, exact decimals and cross-link checks.
from pages.prices_api import PriceRevisions, PriceConfirm, PriceRevisionDetail
from pages.models import PriceItem, PriceListRevision
price_payload={'operation_id':str(uuid.uuid4()),'client_id':str(uuid.uuid4()),'title':'Security prices',
 'source_url':'https://aokb28.su/prices/','valid_from':'2020-01-01','valid_until':None,
 'items':[{'id':str(uuid.uuid4()),'title':'Fixture price','code':'NONUNIQUE','amount':'1234.50','unit':'study'}]}
assert request(PriceRevisions,'post',price_payload,user=None).status_code in (401,403)
assert request(PriceRevisions,'post',price_payload,user=author).status_code==403
created_price=request(PriceRevisions,'post',price_payload)
assert created_price.status_code==201,created_price.data
assert created_price.data['items'][0]['amount']=='1234.50' and not created_price.data['confirmed']
assert request(PriceRevisions,'post',price_payload).data==created_price.data
price_id=created_price.data['id'];item_id=created_price.data['items'][0]['id']
assert request(PriceRevisionDetail,'get',{},pk=price_id).data['items']==created_price.data['items']
assert request(PriceRevisionDetail,'patch',{},pk=price_id).status_code==405
confirmation={'operation_id':str(uuid.uuid4()),'verified':True}
assert request(PriceConfirm,'post',confirmation,user=author,pk=price_id).status_code==403
confirmed=request(PriceConfirm,'post',confirmation,pk=price_id)
assert confirmed.status_code==200 and confirmed.data['current']
assert request(PriceConfirm,'post',confirmation,pk=price_id).data==confirmed.data
for amount in ['-1.00','1.001','NaN',12.5]:
    bad=copy.deepcopy(price_payload);bad['operation_id']=str(uuid.uuid4());bad['client_id']=str(uuid.uuid4());bad['items'][0]['id']=str(uuid.uuid4());bad['items'][0]['amount']=amount
    before=PriceListRevision.objects.count()
    assert request(PriceRevisions,'post',bad).status_code==400
    assert PriceListRevision.objects.count()==before
for source in ['javascript:alert(1)','https://aokb28.su.evil.test/prices']:
    bad=copy.deepcopy(price_payload);bad['operation_id']=str(uuid.uuid4());bad['client_id']=str(uuid.uuid4());bad['source_url']=source
    assert request(PriceRevisions,'post',bad).status_code==400
link={'id':str(uuid.uuid4()),'revision_id':price_id,'item_id':item_id,'variant_ids':[]}
with_price=payload();with_price['draft']['slug']='with-price';with_price['draft']['price_links']=[link]
priced=request(Services,'post',with_price)
assert priced.status_code==201 and priced.data['draft']['price_links']==[link]
for change in [{'revision_id':str(uuid.uuid4())},{'item_id':str(uuid.uuid4())},{'variant_ids':[str(uuid.uuid4())]}]:
    bad=copy.deepcopy(with_price);bad['operation_id']=str(uuid.uuid4());bad['client_id']=str(uuid.uuid4());bad['draft']['slug']='bad-link';bad['draft']['price_links'][0].update(change)
    assert request(Services,'post',bad).status_code==400
ready.price_links=[link];ready.save(update_fields=['price_links'])
r=request(ServiceReadiness,'get',{},pk=ready.id)
assert any(c['code']=='prices' and c['ok'] for c in r.data['checks'])
assert '1234.50' in str(r.data['preview'])
revision=PriceListRevision.objects.get(pk=price_id);revision.valid_until='2021-01-01';revision.save(update_fields=['valid_until'])
r=request(ServiceReadiness,'get',{},pk=ready.id)
assert any(c['code']=='prices' and not c['ok'] for c in r.data['checks'])
assert '1234.50' not in str(r.data['preview'])
csrf=APIClient(enforce_csrf_checks=True);csrf.force_login(editor)
assert csrf.post('/api/cms/price-revisions/',price_payload,format='json').status_code==403
assert csrf.post('/api/cms/price-revisions/'+price_id+'/confirm/',confirmation,format='json').status_code==403
print('Prices security OK: roles/CSRF, replay, immutable API, Decimal validation, origin checks, atomic rollback, link ownership, expired-price exclusion.')

from pages.service_publication import ServicePublish, ServiceUnpublish, public_service
revision.valid_until=None;revision.save(update_fields=['valid_until'])
ready.instructions=copy.deepcopy(base['instructions']);ready.instructions[0]['checked_at']=timezone.now().isoformat();ready.save(update_fields=['instructions'])
review=request(ServiceReadiness,'get',{},pk=ready.id).data
assert review['checks_passed'],review
publication_request={'operation_id':str(uuid.uuid4()),'expected_revision':ready.draft_revision,'expected_publication_version':0,'review_fingerprint':review['review_fingerprint']}
assert request(ServicePublish,'post',publication_request,user=author,pk=ready.id).status_code==403
bad=dict(publication_request,review_fingerprint='stale',operation_id=str(uuid.uuid4()))
assert request(ServicePublish,'post',bad,pk=ready.id).status_code==409
published=request(ServicePublish,'post',publication_request,pk=ready.id)
assert published.status_code==200,published.data
assert published.data['publication']['version']==1
assert request(ServicePublish,'post',publication_request,pk=ready.id).data==published.data
document=public_service(ready.slug)
assert document['content']==review['preview'] and 'review_fingerprint' not in document
ready.summary='PRIVATE NEW DRAFT';ready.save(update_fields=['summary'])
assert public_service(ready.slug)==document
from pages.cms_service import resolve_public_page
assert resolve_public_page('/services/'+ready.slug+'/')['content']==document['content']
pub=ServicePublication.objects.get(service=ready)
pub.price_validity={k:{'from':'2000-01-01','until':'2001-01-01'} for k in pub.price_validity};pub.save(update_fields=['price_validity'])
assert '1234.50' not in str(public_service(ready.slug)['content'])
assert csrf.post('/api/cms/services/'+str(ready.id)+'/publish/',publication_request,format='json').status_code==403
unpublish={'operation_id':str(uuid.uuid4()),'expected_publication_version':1}
removed=request(ServiceUnpublish,'post',unpublish,pk=ready.id)
assert removed.status_code==200 and removed.data['publication']['active'] is False
assert request(ServiceUnpublish,'post',unpublish,pk=ready.id).data==removed.data
try:public_service(ready.slug)
except Exception as error:assert error.status==404 if hasattr(error,'status') else error.status_code==404
else:raise AssertionError('Inactive service exposed')
print('Publication security OK: roles, CSRF, review conflict, replay, snapshot isolation, public resolver, expiry suppression, unpublish 404.')
