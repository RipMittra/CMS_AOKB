from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIRequestFactory, APITestCase
from .builder_api import DemoOnly
from .page_document import normalize_document


class DemoAccessTests(SimpleTestCase):
    @override_settings(BUILDER_DEMO_MODE=False)
    def test_disabled(self):
        request = APIRequestFactory().get('/api/pages/')
        self.assertFalse(DemoOnly().has_permission(request, None))

    @override_settings(BUILDER_DEMO_MODE=True, ALLOWED_HOSTS=['testserver'])
    def test_cross_origin_denied(self):
        request = APIRequestFactory().post('/api/pages/', HTTP_ORIGIN='https://untrusted.example')
        self.assertFalse(DemoOnly().has_permission(request, None))


@override_settings(BUILDER_DEMO_MODE=True, CMS_SCHEMA_MAINTENANCE=False)
class BuilderRoundTripTests(APITestCase):
    @override_settings(CMS_SCHEMA_MAINTENANCE=True)
    def test_obsolete_writes_blocked_during_maintenance(self):
        response=self.client.post('/api/pages/',{'title':'Blocked','slug':'blocked'},format='json')
        self.assertEqual(response.status_code,503)
        self.assertEqual(response.json()['error']['code'],'cms_service_not_ready')

    def test_save_without_admin(self):
        document = {'blocks': [{'id':'title', 'type':'heading', 'settings':{'text':'АОКБ', 'level':'h1'}}]}
        response = self.client.post('/api/pages/', {'title':'Тест', 'slug':'test-page', 'content':document}, format='json')
        self.assertEqual(response.status_code, 201)
        url = f"/api/pages/{response.data['id']}/"
        document['blocks'].append({'id':'line', 'type':'divider', 'settings':{}})
        self.assertEqual(self.client.patch(url, {'content':document}, format='json').status_code, 200)
        self.assertEqual(self.client.get(url).data['content'], normalize_document(document))
        invalid = {'blocks':[{'id':'bad', 'type':'script'}]}
        self.assertEqual(self.client.patch(url, {'content':invalid}, format='json').status_code, 400)
        self.assertEqual(self.client.get(url).data['content'], normalize_document(document))
