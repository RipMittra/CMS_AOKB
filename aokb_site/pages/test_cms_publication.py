import uuid
from concurrent.futures import ThreadPoolExecutor
from django.test import TestCase, TransactionTestCase
from django.db import close_old_connections
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from .test_cms_api import user, creation
from .models import Page, PagePublication, CmsOperation
from .cms_service import write_draft, change_publication, CmsError


class PublicationApiTests(TestCase):
    def setUp(self):
        self.editor = user('editor','Editor')
        self.author = user('author')
        self.page,_,_ = write_draft(self.author,creation())
        self.client = APIClient()
        self.client.force_login(self.editor)
        self.visitor = APIClient()

    def operation(self, action='publish', version=0, revision=1, op=None, pk=None):
        payload = dict(operation_id=op or str(uuid.uuid4()),expected_publication_version=version)
        if action == 'publish':
            payload['expected_revision'] = revision
        return self.client.post(f"/api/cms/pages/{pk or self.page['id']}/{action}/",payload,format='json')

    def resolve(self,path='/page/'):
        return self.visitor.get('/api/public/pages/resolve/',{'path':path})

    def test_full_cycle_and_public_snapshot(self):
        self.assertEqual(self.resolve().status_code,404)
        response = self.operation()
        self.assertEqual(response.status_code,200,response.data)
        self.assertEqual(response.data['publication']['version'],1)
        pub = PagePublication.objects.get()
        self.assertEqual(pub.published_by,self.editor)
        patch = dict(operation_id=str(uuid.uuid4()),expected_revision=1,changes={'title':'Private draft','seo_description':'Private SEO'})
        self.client.force_login(self.author)
        changed = self.client.patch(f"/api/cms/pages/{self.page['id']}/",patch,format='json')
        self.assertEqual(changed.status_code,200)
        response = self.resolve('/PAGE')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data['title'],'Page')
        self.assertNotIn('Private',str(response.data))
        self.assertNotIn('draft_revision',response.data)
        self.assertNotIn('client_id',response.data)
        self.client.force_login(self.editor)
        self.assertEqual(self.operation(version=1,revision=2).status_code,200)
        self.assertEqual(self.resolve().data['title'],'Private draft')
        self.assertEqual(self.resolve().data['seo_description'],'Private SEO')

    def test_publish_replay_after_newer_publication(self):
        op = str(uuid.uuid4())
        self.assertEqual(self.operation(op=op).status_code,200)
        self.assertEqual(self.operation(version=1).status_code,200)
        replay = self.operation(op=op)
        self.assertEqual(replay['Idempotency-Replayed'],'true')
        self.assertEqual(replay.data['publication']['version'],1)
        self.assertEqual(PagePublication.objects.get().publication_version,2)
        self.assertEqual(self.operation(version=1,op=op).data['error']['code'],'operation_payload_mismatch')

    def test_unpublish_replay_and_reactivate(self):
        self.operation()
        op = str(uuid.uuid4())
        result = self.operation('unpublish',version=1,op=op)
        self.assertEqual(result.data['publication']['version'],2)
        self.assertEqual(self.resolve().status_code,404)
        self.assertEqual(self.operation('unpublish',version=1,op=op).status_code,200)
        self.assertEqual(PagePublication.objects.get().publication_version,2)
        self.assertEqual(self.operation('unpublish',version=2).data['publication']['version'],2)
        self.assertEqual(self.operation(version=2).data['publication']['version'],3)
        self.assertEqual(self.resolve().status_code,200)
        self.assertEqual(self.operation('unpublish',version=1).data['error']['code'],'publication_version_conflict')

    def test_rights_csrf_and_versions(self):
        self.client.force_login(self.author)
        self.assertEqual(self.operation().status_code,403)
        self.client.logout()
        self.assertEqual(self.operation().status_code,401)
        self.client.force_login(self.editor)
        self.assertEqual(self.operation(revision=2).data['error']['code'],'revision_conflict')
        self.assertEqual(self.operation(version=1).data['error']['code'],'publication_version_conflict')
        strict = APIClient(enforce_csrf_checks=True)
        strict.force_login(self.editor)
        result = strict.post(f"/api/cms/pages/{self.page['id']}/publish/",{},format='json')
        self.assertEqual(result.data['error']['code'],'csrf_failed')
        self.assertEqual(PagePublication.objects.count(),0)

    def test_path_conflict_inactive_reservation(self):
        other = Page.objects.create(title='Other',slug='other')
        PagePublication.objects.create(page=other,title='Reserved',path='/page/',source_revision=1,published_at=timezone.now(),is_active=False)
        result = self.operation()
        self.assertEqual(result.data['error']['code'],'path_conflict')
        self.assertEqual(PagePublication.objects.count(),1)

    def test_ancestor_change_blocks_child(self):
        self.operation()
        child,_,_ = write_draft(self.editor,{**creation(parent=self.page['id']),'slug':'child'})
        write_draft(self.editor,dict(operation_id=str(uuid.uuid4()),expected_revision=1,changes={'slug':'renamed'}),self.page['id'])
        result = self.operation(pk=child['id'])
        self.assertEqual(result.data['error']['code'],'ancestor_path_unpublished')

    def test_published_subtree_address_change_blocked(self):
        self.operation()
        child,_,_ = write_draft(self.editor,{**creation(parent=self.page['id']),'slug':'child'})
        self.assertEqual(self.operation(pk=child['id']).status_code,200)
        write_draft(self.editor,dict(operation_id=str(uuid.uuid4()),expected_revision=1,changes={'slug':'renamed'}),self.page['id'])
        result = self.operation(version=1,revision=2)
        self.assertEqual(result.data['error']['code'],'subtree_publication_required')
        self.assertEqual(self.resolve().status_code,200)

    def test_leaf_address_change_blocked_without_redirects(self):
        self.operation()
        write_draft(self.editor,dict(operation_id=str(uuid.uuid4()),expected_revision=1,changes={'slug':'renamed'}),self.page['id'])
        self.assertEqual(self.operation(version=1,revision=2).data['error']['code'],'public_path_change_blocked')

    def test_legacy_reads_only_new_snapshots(self):
        page = Page.objects.get()
        page.is_published=True
        page.published_content={'secret':'Old state'}
        page.save()
        self.assertEqual(self.visitor.get('/api/public/pages/').data,[])
        self.operation()
        legacy = self.visitor.get('/api/public/pages/page/')
        self.assertEqual(legacy.data['title'],'Page')
        self.assertNotIn('secret',str(legacy.data))
        other = Page.objects.create(title='Other',slug='other')
        PagePublication.objects.create(page=other,title='Other',path='/other/page/',source_revision=1,published_at=timezone.now())
        self.assertEqual(self.visitor.get('/api/public/pages/page/').data['error']['code'],'ambiguous_legacy_slug')

    def test_parent_unpublish_leaves_child_public(self):
        self.operation()
        child,_,_ = write_draft(self.editor,{**creation(parent=self.page['id']),'slug':'child'})
        self.operation(pk=child['id'])
        self.operation('unpublish',version=1)
        self.assertEqual(self.resolve('/page/child/').status_code,200)

    def test_invalid_documents_and_query_do_not_publish(self):
        Page.objects.filter(pk=self.page['id']).update(content={'schemaVersion':2,'blocks':None})
        self.assertEqual(self.operation().data['error']['code'],'validation_error')
        self.assertEqual(PagePublication.objects.count(),0)
        for path in ('missing-leading-slash','/../','//page/','/page?x=1'):
            self.assertEqual(self.resolve(path).status_code,400)


class PublicationConcurrencyTests(TransactionTestCase):
    def test_competing_publications_and_duplicate_replay(self):
        editor = user('parallel-editor','Editor')
        page,_,_ = write_draft(editor,creation())
        def worker(payload):
            close_old_connections()
            try:
                try:
                    _,replay = change_publication(get_user_model().objects.get(pk=editor.pk),page['id'],payload)
                    return 'replay' if replay else 'ok'
                except CmsError as exc:
                    return exc.code
            finally:
                close_old_connections()
        def payload():
            return dict(operation_id=str(uuid.uuid4()),expected_revision=1,expected_publication_version=0)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = sorted(pool.map(worker,[payload(),payload()]))
        self.assertEqual(results,['ok','publication_version_conflict'])
        pub = PagePublication.objects.get()
        self.assertEqual(pub.publication_version,1)
        request = {**payload(),'expected_publication_version':1}
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = sorted(pool.map(worker,[request,request]))
        self.assertEqual(results,['ok','replay'])
        self.assertEqual(PagePublication.objects.get().publication_version,2)
