from types import SimpleNamespace
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, RequestFactory, override_settings
from django.urls import resolve
from rest_framework.test import APIClient

from .cms_access import RequireCmsPolicy
from .models import Page


class CmsGateTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user('restricted', password='test-only')
        self.author = Group.objects.get_or_create(name='Author')[0]
        self.editor = Group.objects.get_or_create(name='Editor')[0]

    def test_registration(self):
        from pages.urls import urlpatterns
        from nsi.urls import urlpatterns as nsi
        from .cms_access import PUBLIC
        for pattern in [*urlpatterns, *nsi]:
            route = str(pattern.pattern)
            if not route or route.startswith('api/public/') or '/' + route in PUBLIC:
                continue
            with self.subTest(route=route):
                self.assertTrue(pattern.callback.cls.cms_protected)
                probe = re.sub(r'<int:\w+>', '1', route)
                probe = re.sub(r'<uuid:\w+>', '00000000-0000-4000-8000-000000000001', probe)
                probe = re.sub(r'<str:\w+>', 'test', probe)
                prefix = '/api/cms/nsi/' if pattern in nsi else '/'
                self.assertIn(self.client.options(prefix + probe).status_code, (401, 403))

    def test_unclassified_route_closed(self):
        request = RequestFactory().get('/api/cms/new/')
        request.resolver_match = SimpleNamespace(route='api/cms/new/')
        with self.assertLogs('django.security.cms'):
            denied = RequireCmsPolicy(None).process_view(request, lambda req: None, (), {})
        self.assertEqual(denied.status_code, 403)

    def test_no_role_login_or_legacy_read(self):
        response = self.client.post('/api/auth/login/', {'username':'restricted','password':'test-only'})
        self.assertEqual(response.status_code, 403)
        self.assertNotIn('_auth_user_id', self.client.session)
        page = Page.objects.create(title='Internal',slug='internal',created_by=self.user)
        self.client.force_login(self.user)
        with self.assertLogs('django.security.cms'):
            for url in ('/api/admin/pages/', f'/api/admin/pages/{page.pk}/',
                        '/api/cms/pages/', '/api/cms/nsi/dictionaries/', '/api/media/'):
                self.assertEqual(self.client.get(url).status_code,403)
        self.assertEqual(self.client.get('/api/auth/me/').status_code,403)

    def test_immediate_revocation(self):
        self.user.groups.add(self.editor)
        self.client.force_login(self.user)
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.data['role'],'Editor')
        self.assertEqual(response['Cache-Control'],'private, no-store')
        self.assertLessEqual(self.client.session.get_expiry_age(), 28800)
        self.user.groups.clear()
        with self.assertLogs('django.security.cms'):
            self.assertEqual(self.client.get('/api/cms/pages/').status_code,403)

    def test_author_cannot_publish_or_manage_other_sections(self):
        self.user.groups.add(self.author)
        self.client.force_login(self.user)
        with self.assertLogs('django.security.cms'):
            self.assertEqual(self.client.post('/api/cms/pages/1/publish/').status_code,403)
            self.assertEqual(self.client.delete('/api/cms/pages/1/').status_code,403)
            self.assertEqual(self.client.get('/api/cms/services/').status_code,403)
        self.assertEqual(self.client.get('/api/cms/pages/').status_code,200)

    @override_settings(CMS_SCHEMA_MAINTENANCE=False)
    def test_legacy_admin_read_only(self):
        self.user.groups.add(self.editor)
        self.client.force_login(self.user)
        self.assertEqual(self.client.post('/api/admin/pages/', {}).status_code,405)

    def test_public_views_keep_their_own_policy(self):
        self.assertEqual(self.client.get('/api/public/navigation/').status_code,200)
        for url in ('/api/public/reviews/', '/api/auth/csrf/', '/api/public/pages/resolve/'):
            self.assertFalse(getattr(resolve(url).func.cls, 'cms_protected', False))
