"""Security regression checks for the obsolete builder endpoints."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import override_settings
from rest_framework.test import APITestCase
from .models import Page


class BuilderAccessTests(APITestCase):
    def setUp(self):
        self.author = get_user_model().objects.create_user('legacy-author')
        self.author.groups.add(Group.objects.get_or_create(name='Author')[0])
        self.editor = get_user_model().objects.create_user('legacy-editor')
        self.editor.groups.add(Group.objects.get_or_create(name='Editor')[0])
        self.page = Page.objects.create(title='Secret draft', slug='secret', created_by=self.author)
        self.detail = f'/api/pages/{self.page.pk}/'

    @override_settings(BUILDER_DEMO_MODE=True)
    def test_anonymous_denied_even_with_stale_demo_setting(self):
        for path in ('/api/pages/', self.detail):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 401)
            self.assertNotContains(response, 'Secret draft', status_code=401)
        for path in ('/api/media/', '/api/documents/'):
            self.assertEqual(self.client.get(path).status_code, 403)

    def test_role_and_ownership_checks(self):
        other = get_user_model().objects.create_user('other')
        self.client.force_login(other)
        self.assertEqual(self.client.get('/api/pages/').status_code, 403)
        other.groups.add(Group.objects.get_or_create(name='Author')[0])
        self.assertEqual(self.client.get('/api/pages/').data, [])
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        for user in (self.author, self.editor):
            self.client.force_login(user)
            response = self.client.get(self.detail)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data, self.client.get(f'/api/cms/pages/{self.page.pk}/').data)
            self.assertEqual(response['Cache-Control'], 'private, no-store')

    @override_settings(CMS_SCHEMA_MAINTENANCE=False)
    def test_old_writes_stay_closed_without_maintenance(self):
        self.client.force_login(self.editor)
        self.assertEqual(self.client.post('/api/pages/', {}, format='json').status_code, 405)
        self.assertEqual(self.client.patch(self.detail, {}, format='json').status_code, 405)

    def test_image_access_for_editor(self):
        self.client.force_login(self.editor)
        self.assertEqual(self.client.get('/api/media/').status_code, 200)
