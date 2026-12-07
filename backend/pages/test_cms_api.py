import copy
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from django.test import TestCase, TransactionTestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import close_old_connections
from django.utils import timezone
from rest_framework.test import APIClient
from .models import Page, PagePublication, PagePlacementGrant, CmsOperation
from .cms_service import write_draft, CmsError


def user(name, role='Author'):
    u = get_user_model().objects.create_user(username=name,password='test-only-password')
    if role:
        u.groups.add(Group.objects.get_or_create(name=role)[0])
    return u


def creation(**overrides):
    return dict(operation_id=str(uuid.uuid4()),client_id=str(uuid.uuid4()),title='Page',slug='page',**overrides)


class DraftApiTests(TestCase):
    def setUp(self):
        self.author = user('author')
        self.editor = user('editor','Editor')
        self.client = APIClient()
        self.client.force_login(self.author)

    def create(self, payload=None):
        response = self.client.post('/api/cms/pages/',payload or creation(),format='json')
        self.assertEqual(response.status_code,201,response.data)
        return response.data

    def patch(self, page, changes, revision=None, operation=None):
        payload = dict(operation_id=operation or str(uuid.uuid4()),expected_revision=revision or page['draft_revision'],changes=changes)
        return self.client.patch(f"/api/cms/pages/{page['id']}/",payload,format='json')

    def test_create_and_read_contract(self):
        data = self.create()
        self.assertEqual(data['draft']['content'],{'schemaVersion':2,'blocks':[]})
        self.assertEqual(data['publication']['version'],0)
        response = self.client.get(f"/api/cms/pages/{data['id']}/")
        self.assertEqual(response.data,data)
        self.assertEqual(response['Cache-Control'],'private, no-store')

    def test_anonymous_and_no_role(self):
        self.client.logout()
        self.assertEqual(self.client.post('/api/cms/pages/',creation(),format='json').status_code,401)
        self.assertEqual(self.client.get('/api/cms/pages/1/').status_code,401)
        self.client.force_login(user('no-role',None))
        self.assertEqual(self.client.post('/api/cms/pages/',creation(),format='json').status_code,403)

    def test_foreign_draft_hidden_editor_can_read(self):
        data = self.create()
        self.client.force_login(user('other'))
        self.assertEqual(self.client.get(f"/api/cms/pages/{data['id']}/").status_code,404)
        self.client.force_login(self.editor)
        self.assertEqual(self.client.get(f"/api/cms/pages/{data['id']}/").status_code,200)

    def test_create_replay_and_payload_mismatch(self):
        payload = creation()
        original = self.create(payload)
        replay = self.client.post('/api/cms/pages/',payload,format='json')
        self.assertEqual(replay.status_code,200)
        self.assertEqual(replay.data,original)
        self.assertEqual(replay['Idempotency-Replayed'],'true')
        payload['title']='Changed'
        self.assertEqual(self.client.post('/api/cms/pages/',payload,format='json').data['error']['code'],'operation_payload_mismatch')
        self.assertEqual(Page.objects.count(),1)

    def test_client_id_conflict(self):
        data = self.create()
        payload = creation()
        payload['client_id'] = data['client_id']
        self.assertEqual(self.client.post('/api/cms/pages/',payload,format='json').data['error']['code'],'client_id_conflict')

    def test_patch_revision_replay_noop_and_conflict(self):
        data = self.create()
        op = str(uuid.uuid4())
        response = self.patch(data,{'title':'New'},operation=op)
        self.assertEqual(response.data['draft_revision'],2)
        replay = self.patch(data,{'title':'New'},operation=op)
        self.assertEqual(replay.status_code,200)
        self.assertEqual(replay.data['draft_revision'],2)
        self.assertEqual(self.patch(data,{'title':'Other'}).data['error']['code'],'revision_conflict')
        noop = self.patch(response.data,{'title':'New'})
        self.assertEqual(noop.data['draft_revision'],2)

    def test_replay_permissions_refreshed(self):
        payload = creation()
        self.create(payload)
        self.author.groups.add(Group.objects.get(name='Editor'))
        replay = self.client.post('/api/cms/pages/',payload,format='json')
        self.assertTrue(replay.data['permissions']['can_publish'])
        self.author.groups.clear()
        self.assertEqual(self.client.post('/api/cms/pages/',payload,format='json').status_code,403)

    def test_parent_grants_and_author_section_move(self):
        parent = Page.objects.create(title='Parent',slug='parent',created_by=self.editor)
        payload = creation(parent=parent.pk)
        self.assertEqual(self.client.post('/api/cms/pages/',payload,format='json').status_code,404)
        PagePlacementGrant.objects.create(parent=parent,user=self.author)
        child = self.create(payload)
        self.assertEqual(child['draft']['draft_path'],'/parent/page/')
        self.client.force_login(self.editor)
        nested = creation(parent=child['id'])
        nested['slug']='nested'
        self.create(nested)
        self.client.force_login(self.author)
        self.assertEqual(self.patch(child,{'slug':'renamed'}).status_code,403)

    def test_cycle_is_rejected_and_rolled_back(self):
        self.client.force_login(self.editor)
        root = self.create()
        child_payload = creation(parent=root['id'])
        child_payload['slug']='child'
        child = self.create(child_payload)
        result = self.patch(root,{'parent':child['id']})
        self.assertEqual(result.data['error']['code'],'invalid_parent')
        self.assertIsNone(Page.objects.get(pk=root['id']).parent_id)

    def test_reserved_and_long_descendant_paths(self):
        payload = creation()
        payload['slug']='builder'
        self.assertEqual(self.client.post('/api/cms/pages/',payload,format='json').status_code,400)
        self.assertEqual(Page.objects.count(),0)
        self.client.force_login(self.editor)
        parent = None
        for i in range(5):
            payload = creation(parent=parent)
            payload['slug']='x'*190
            parent = self.create(payload)['id']
        payload = creation(parent=parent)
        payload['slug']='x'*190
        self.assertEqual(self.client.post('/api/cms/pages/',payload,format='json').status_code,400)
        self.assertEqual(Page.objects.count(),5)

    def test_validation_no_partial_writes(self):
        data = self.create()
        for changes in ({'content':None},{'publication_version':1},{'slug':'UPPER'},{'title':'','seo_title':'oops'},{'parent':True}):
            self.assertEqual(self.patch(data,changes).status_code,400)
        self.assertEqual(Page.objects.get().draft_revision,1)
        self.assertEqual(CmsOperation.objects.count(),1)

    def test_published_author_edits_draft_only(self):
        data = self.create()
        page = Page.objects.get()
        PagePublication.objects.create(page=page,title='Published',path='/page/',source_revision=1,published_at=timezone.now())
        response = self.patch(data,{'title':'Draft','seo_description':'SEO'})
        self.assertEqual(response.status_code,200)
        self.assertEqual(PagePublication.objects.get().title,'Published')
        self.assertTrue(response.data['status']['has_unpublished_changes'])

    def test_expired_create_is_still_deduplicated(self):
        payload = creation()
        self.create(payload)
        CmsOperation.objects.update(expires_at=timezone.now()-timedelta(days=1))
        self.assertEqual(self.client.post('/api/cms/pages/',payload,format='json').data['error']['code'],'client_id_conflict')

    def test_csrf_and_legacy_guard(self):
        strict = APIClient(enforce_csrf_checks=True)
        strict.force_login(self.author)
        response = strict.post('/api/cms/pages/',creation(),format='json')
        self.assertEqual(response.status_code,403)
        self.assertEqual(response.data['error']['code'],'csrf_failed')
        self.assertEqual(self.client.post('/api/pages/',{},format='json').status_code,503)

    def test_list_is_scoped_to_owner(self):
        self.create()
        Page.objects.create(title='Hidden',slug='hidden',created_by=self.editor)
        response=self.client.get('/api/cms/pages/')
        self.assertEqual(len(response.data),1)
        self.client.force_login(self.editor)
        self.assertEqual(len(self.client.get('/api/cms/pages/').data),2)

    def test_parent_picker_does_not_expose_content(self):
        parent=Page.objects.create(title='Allowed',slug='allowed',created_by=self.editor)
        self.assertEqual(self.client.get('/api/cms/allowed-parents/').data,[])
        PagePlacementGrant.objects.create(parent=parent,user=self.author)
        rows=self.client.get('/api/cms/allowed-parents/').data
        self.assertEqual(set(rows[0]),{'id','title','path'})

    def test_real_login_csrf_and_draft_request(self):
        client=APIClient(enforce_csrf_checks=True)
        credentials={'username':'author','password':'test-only-password'}
        self.assertEqual(client.post('/api/auth/login/',credentials,format='json').status_code,403)
        token=client.get('/api/auth/csrf/').data['csrfToken']
        response=client.post('/api/auth/login/',credentials,format='json',HTTP_X_CSRFTOKEN=token,HTTP_ORIGIN='http://127.0.0.1:3001')
        self.assertEqual(response.status_code,200,response.data)
        rotated=client.cookies['csrftoken'].value
        result=client.post('/api/cms/pages/',creation(),format='json',HTTP_X_CSRFTOKEN=rotated,HTTP_ORIGIN='http://127.0.0.1:3001')
        self.assertEqual(result.status_code,201,result.data)


class ConcurrentDraftTests(TransactionTestCase):
    def setUp(self):
        self.u = user('concurrent','Editor')

    def run_parallel(self,payloads,pk=None):
        def work(payload):
            close_old_connections()
            try:
                u = get_user_model().objects.get(pk=self.u.pk)
                try:
                    return write_draft(u,payload,pk)[1]
                except CmsError as exc:
                    return exc.status
            finally:
                close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            return sorted(pool.map(work,payloads))

    def test_concurrent_creation_replay(self):
        payload = creation()
        self.assertEqual(self.run_parallel([payload,copy.deepcopy(payload)]),[200,201])
        self.assertEqual(Page.objects.count(),1)
        self.assertEqual(CmsOperation.objects.count(),1)

    def test_concurrent_revision_conflict(self):
        data,_,_ = write_draft(self.u,creation())
        payloads = [dict(operation_id=str(uuid.uuid4()),expected_revision=1,changes={'title':title}) for title in ('A','B')]
        self.assertEqual(self.run_parallel(payloads,data['id']),[200,409])
        self.assertEqual(Page.objects.get().draft_revision,2)
