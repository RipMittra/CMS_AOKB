import copy, json, uuid
from pathlib import Path
from django.test import SimpleTestCase,TestCase
from .page_document import normalize_document


class SectionContentTests(SimpleTestCase):
    def document(self,**extra):
        return {'blocks':[{'id':'directory','type':'contactDirectory','settings':{
            'title':'Contacts','entries':[{'name':'Office','address':'','hours':'','phone':'','email':'info@example.org'}],
            'siteContacts':False,'searchable':True,**extra}}]}

    def test_email_and_search_survive_persistence(self):
        doc=normalize_document(self.document())
        self.assertEqual(doc['blocks'][0]['data']['entries'][0]['email'],'info@example.org')
        self.assertTrue(doc['blocks'][0]['data']['searchable'])
        self.assertEqual(normalize_document(doc),doc)

    def test_legacy_directory_remains_valid(self):
        doc=self.document()
        del doc['blocks'][0]['settings']['entries'][0]['email']
        del doc['blocks'][0]['settings']['searchable']
        normalize_document(doc)

    def test_invalid_optional_fields_rejected(self):
        with self.assertRaises(ValueError): normalize_document(self.document(searchable='yes'))
        doc=self.document();doc['blocks'][0]['settings']['entries'][0]['email']=17
        with self.assertRaises(ValueError): normalize_document(doc)


class PresetApiRoundtripTests(TestCase):
    def test_all_browser_presets_save_publish_and_read(self):
        from rest_framework.test import APIClient
        from .test_cms_api import user
        client=APIClient();client.force_login(user('preset-editor','Editor'))
        fixtures=json.loads((Path(__file__).parent/'fixtures'/'section-presets.json').read_text(encoding='utf-8'))
        for fixture in fixtures:
            with self.subTest(preset=fixture['id']):
                response=client.post('/api/cms/pages/',{'operation_id':str(uuid.uuid4()),'client_id':str(uuid.uuid4()),
                    'title':fixture['id'],'slug':'preset-'+fixture['id'].lower(),'content':fixture['document']},format='json')
                self.assertEqual(response.status_code,201,response.data)
                self.assertEqual(response.data['draft']['content'],fixture['document'])
                pk=response.data['id']
                edited=copy.deepcopy(fixture['document'])
                edited['blocks'][0]['data']['text']='Проверенная редакция'
                for block in edited['blocks']:
                    if block['type']=='infoTiles':
                        block['data']['searchable']=True
                        block['data']['filterable']=True
                        if not block['data']['items']:
                            block['data']['items'].append({'id':'test-tile','title':'Проверочная карточка','description':'','actionType':'none'})
                        block['data']['items'][0]['category']='Проверочная категория'
                    if block['type']=='contactDirectory':
                        if not block['data']['entries']:
                            block['data']['entries'].append({'id':'test-contact','name':'Проверочный контакт','address':'','hours':'','phone':''})
                        block['data']['entries'][0]['group']='Проверочная группа'
                saved=client.patch(f'/api/cms/pages/{pk}/',{'operation_id':str(uuid.uuid4()),
                    'expected_revision':response.data['draft_revision'],'changes':{'content':edited}},format='json')
                self.assertEqual(saved.status_code,200,saved.data)
                draft=client.get(f'/api/cms/pages/{pk}/')
                self.assertEqual(draft.status_code,200,draft.data)
                self.assertEqual(draft.data['draft']['content'],edited)
                self.assertEqual(draft.data['draft_revision'],2)
                result=client.post(f'/api/cms/pages/{pk}/publish/',{'operation_id':str(uuid.uuid4()),
                    'expected_revision':draft.data['draft_revision'],'expected_publication_version':0},format='json')
                self.assertEqual(result.status_code,200,result.data)
                public=APIClient().get('/api/public/pages/resolve/',{'path':'/preset-'+fixture['id'].lower()+'/'})
                self.assertEqual(public.status_code,200)
                self.assertEqual(public.data['content'],edited)


class SectionFieldsTests(SimpleTestCase):
    def test_new_fields_and_invalid_values(self):
        entry={'id':'stable','name':'Office','address':'','hours':'','phone':'','email':'','group':'Group'}
        content={'blocks':[{'id':'dir','type':'contactDirectory','settings':{'entries':[entry]}}]}
        self.assertEqual(normalize_document(content)['blocks'][0]['data']['entries'][0]['id'],'stable')
        for patch in ({'id':'bad id'},{'id':''},{'id':12},{'group':12},{'email':12}):
            broken=copy.deepcopy(content);broken['blocks'][0]['settings']['entries'][0].update(patch)
            with self.subTest(patch=patch),self.assertRaises(ValueError):normalize_document(broken)
        broken=copy.deepcopy(content);broken['blocks'][0]['settings']['entries'].append(entry)
        with self.assertRaises(ValueError):normalize_document(broken)
        for settings in ({'searchable':'yes'},{'filterable':1},{'items':[{'category':1}]},{'items':[{'actionUrl':1}]}):
            with self.subTest(settings=settings),self.assertRaises(ValueError):
                normalize_document({'blocks':[{'id':'tiles','type':'infoTiles','settings':settings}]})


class LinkOptionsTests(TestCase):
    def test_options_use_published_titles_and_never_expose_foreign_drafts(self):
        from rest_framework.test import APIClient
        from .test_cms_api import user,creation
        client=APIClient()
        self.assertEqual(client.get('/api/cms/link-options/').status_code,401)
        client.force_login(user('link-editor','Editor'))
        root=client.post('/api/cms/pages/',dict(creation(),title='Published title',slug='root'),format='json').data
        child=client.post('/api/cms/pages/',dict(creation(),title='Child',slug='child',parent=root['id']),format='json').data
        for page in (root,child):
            published=client.post(f"/api/cms/pages/{page['id']}/publish/",{'operation_id':str(uuid.uuid4()),'expected_revision':1,'expected_publication_version':0},format='json')
            self.assertEqual(published.status_code,200,published.data)
        updated=client.patch(f"/api/cms/pages/{root['id']}/",{'operation_id':str(uuid.uuid4()),'expected_revision':1,'changes':{'title':'Foreign secret draft'}},format='json')
        self.assertEqual(updated.status_code,200,updated.data)
        options=client.get('/api/cms/link-options/').data
        self.assertTrue(any(row['title']=='Foreign secret draft' and row['state']=='draft' for row in options))
        client.force_login(user('link-author'))
        own=client.post('/api/cms/pages/',dict(creation(),title='Own draft',slug='own'),format='json')
        self.assertEqual(own.status_code,201,own.data)
        response=client.get('/api/cms/link-options/')
        self.assertEqual(response.status_code,200,response.data)
        self.assertEqual(response['Cache-Control'],'private, no-store')
        self.assertTrue(any(row['title']=='Own draft' and row['state']=='draft' for row in response.data))
        self.assertTrue(any(row['title']=='Published title' and row['state']=='published' for row in response.data))
        self.assertTrue(any(row['path']=='/root/child/' for row in response.data))
        self.assertFalse(any(row['title']=='Foreign secret draft' or 'content' in row for row in response.data))
