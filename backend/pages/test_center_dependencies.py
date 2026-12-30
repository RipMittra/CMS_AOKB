from django.contrib.auth.models import Group, User
from django.test import TestCase
from rest_framework.test import APIClient

from .cms_service import CmsError
from .medical_page_publication import check_directory_publication
from .models import ContactDirectory, EmployeeRecord


class CenterDependenciesTests(TestCase):
    def setUp(self):
        self.person = EmployeeRecord.objects.create(draft={'fields': {'name': 'Черновик'}})
        self.catalog = {'type': 'catalog', 'data': {'preset': 'centers'}, 'children': []}
        self.document = {'blocks': [self.catalog]}

    def test_staff_requires_publication(self):
        self.catalog['children'].append({'type': 'employees', 'data': {
            'items': [{'id': f'profile-{self.person.pk}'}]}})
        with self.assertRaises(CmsError):
            check_directory_publication(self.document)
        self.person.published = self.person.draft
        self.person.is_active = True
        self.person.save()
        check_directory_publication(self.document)

    def test_contact_versions(self):
        self.catalog['children'].append({'type': 'contactDirectory', 'data': {
            'contactMode': 'selected', 'selectedContactIds': ['office']}})
        contacts = ContactDirectory.objects.create(pk=1, draft_block={
            'data': {'entries': [{'id': 'office', 'phone': '123456'}]}})
        with self.assertRaises(CmsError):
            check_directory_publication(self.document)
        contacts.published_block = contacts.draft_block
        contacts.save()
        check_directory_publication(self.document)

    def test_draft_only_for_editor(self):
        client = APIClient()
        path = f'/api/cms/employees/resolve/?ids={self.person.pk}'
        self.assertEqual(client.get(path).status_code, 401)
        self.assertEqual(client.get(path.replace('/cms/', '/public/')).data['items'], [])
        user = User.objects.create_user('center-editor')
        client.force_login(user)
        self.assertEqual(client.get(path).status_code, 403)
        user.groups.add(Group.objects.get_or_create(name='Editor')[0])
        response = client.get(path)
        self.assertEqual(response.data['items'][0]['name'], 'Черновик')
        self.assertIn('no-store', response['Cache-Control'])
