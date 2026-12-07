import uuid
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from .test_cms_api import user,creation
from .cms_service import write_draft
from .models import Page,PagePublication,SiteConfiguration


class HomepageTests(TestCase):
    def setUp(self):
        self.admin=user('cms-admin','Administrator')
        self.client=APIClient();self.client.force_login(self.admin)
        self.a,_,_=write_draft(self.admin,creation())

    def assign(self,page=None,**extra):
        p=page or self.a
        payload={'operation_id':str(uuid.uuid4()),'expected_revision':p['draft_revision'],
          'expected_publication_version':p['publication']['version'],
          'expected_structure_version':p['site']['structure_version'],**extra}
        return self.client.post(f"/api/cms/pages/{p['id']}/set-home/",payload,format='json')

    def test_first_home_and_replay(self):
        op=str(uuid.uuid4())
        result=self.assign(operation_id=op)
        self.assertEqual(result.status_code,200,result.data)
        self.assertEqual(result.data['publication']['path'],'/')
        self.assertEqual(result.data['draft']['draft_path'],'/')
        self.assertEqual(SiteConfiguration.objects.get().home_page_id,self.a['id'])
        self.assertEqual(self.assign(operation_id=op).status_code,200)
        self.assertEqual(PagePublication.objects.get().publication_version,1)
        self.client.logout()
        response=self.client.get('/api/public/pages/resolve/',{'path':'/'})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data['title'],'Page')

    def test_editor_cannot_assign(self):
        self.client.force_login(user('editor','Editor'))
        self.assertEqual(self.assign().status_code,403)
        self.assertFalse(PagePublication.objects.exists())

    def test_structure_and_revision_conflicts(self):
        self.assertEqual(self.assign(expected_revision=0).status_code,400)
        self.assertEqual(self.assign(expected_previous_publication_version=True).status_code,400)
        self.assertEqual(self.assign(expected_structure_version=999).data['error']['code'],'structure_version_conflict')
        self.assertEqual(self.assign(expected_revision=99).data['error']['code'],'revision_conflict')
        self.assertIsNone(SiteConfiguration.objects.get().home_page_id)

    def test_replace_requires_explicit_previous_address(self):
        self.assign()
        b,_,_=write_draft(self.admin,{**creation(),'slug':'second'})
        failed=self.assign(b,expected_previous_publication_version=1)
        self.assertEqual(failed.data['error']['code'],'previous_home_path_required')
        self.assertEqual(PagePublication.objects.get().path,'/')
        result=self.assign(b,expected_previous_publication_version=1,previous_home_path='/page/')
        self.assertEqual(result.status_code,200,result.data)
        self.assertEqual(PagePublication.objects.get(page_id=self.a['id']).path,'/page/')
        self.assertEqual(PagePublication.objects.get(page_id=self.a['id']).publication_version,2)
        self.assertEqual(PagePublication.objects.get(page_id=b['id']).path,'/')

    def test_published_descendant_prevents_silent_relocation(self):
        child=Page.objects.create(title='Child',slug='child',parent_id=self.a['id'])
        PagePublication.objects.create(page=child,title='Child',path='/page/child/',source_revision=1,published_at=timezone.now())
        result=self.assign()
        self.assertEqual(result.data['error']['code'],'subtree_publication_required')
        self.assertIsNone(SiteConfiguration.objects.get().home_page_id)
        self.assertEqual(PagePublication.objects.get().path,'/page/child/')

    def test_root_reservation_conflict_rolls_back(self):
        other=Page.objects.create(title='Reserved',slug='reserved')
        PagePublication.objects.create(page=other,title='Reserved',path='/',source_revision=1,published_at=timezone.now(),is_active=False)
        self.assertEqual(self.assign().data['error']['code'],'path_conflict')
        self.assertIsNone(SiteConfiguration.objects.get().home_page_id)

    def test_nested_page_cannot_be_home(self):
        child,_,_=write_draft(self.admin,{**creation(),'slug':'child','parent':self.a['id']})
        self.assertEqual(self.assign(child).data['error']['code'],'invalid_parent')

    def test_replacement_publication_version_conflict(self):
        self.assign()
        b,_,_=write_draft(self.admin,{**creation(),'slug':'second'})
        self.assertEqual(self.assign(b,expected_previous_publication_version=9,previous_home_path='/page/').data['error']['code'],'previous_home_conflict')
        self.assertEqual(PagePublication.objects.get().path,'/')
