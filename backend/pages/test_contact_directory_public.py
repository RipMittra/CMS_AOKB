"""Public directory and selected entries: tests use mocks, not working data."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
from django.test import SimpleTestCase
from rest_framework.test import APIClient
from .contact_directory import contact_public_content


def directory(block_id, entries, **data):
    return {'id': block_id, 'type': 'contactDirectory', 'data': {'entries': entries, **data}}


class PublicContactDirectoryTests(SimpleTestCase):
    @patch('pages.contact_directory.PagePublication.objects.filter')
    @patch('pages.contact_directory.ContactDirectory.objects.filter')
    def test_api_exposes_only_published_directory(self, directory_filter, publication_filter):
        block = directory('main', [{'id': 'a', 'name': 'Published'}], siteContacts=True)
        directory_filter.return_value.values_list.return_value.first.return_value = block
        response = APIClient().get('/api/public/contact-directory/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {'schemaVersion': 2, 'blocks': [block]})
        self.assertEqual(response['Cache-Control'], 'no-store')
        directory_filter.return_value.values_list.assert_called_once_with('published_block', flat=True)
        publication_filter.assert_not_called()

    @patch('pages.contact_directory.PagePublication.objects.filter')
    @patch('pages.contact_directory.ContactDirectory.objects.filter')
    def test_api_legacy_publication_fallback_and_empty(self, directory_filter, publication_filter):
        directory_filter.return_value.values_list.return_value.first.return_value = None
        block = directory('legacy', [{'name': 'Old contact without ID'}], siteContacts=True)
        publication_filter.return_value.first.return_value = SimpleNamespace(content={'blocks': [block]})
        self.assertEqual(APIClient().get('/api/public/contact-directory/').data['blocks'], [block])
        publication_filter.assert_called_once_with(path='/contacts/', is_active=True)
        publication_filter.return_value.first.return_value = None
        self.assertEqual(APIClient().get('/api/public/contact-directory/').data['blocks'], [])

    @patch('pages.contact_directory.ContactDirectory.objects.filter')
    def test_recursive_selection_is_ordered_and_does_not_insert_main_block(self, directory_filter):
        main = directory('main', [{'id': 'a', 'name': 'A'}, {'id': 'b', 'name': 'B'}, {'name': 'Legacy'}], siteContacts=True)
        directory_filter.return_value.values_list.return_value.first.return_value = main
        selected = directory('selected', [{'id': 'stale'}], contactMode='selected', selectedContactIds=['b', 'missing', 'a'], sourceBlockId='main')
        local = directory('local', [{'id': 'local'}], contactMode='local', sourceBlockId='main')
        content = {'schemaVersion': 2, 'blocks': [{'id': 'tab', 'type': 'tabs', 'data': {}, 'children': [{'id': 'section', 'type': 'section', 'data': {}, 'children': [selected, local]}]}]}
        before = deepcopy(content)
        resolved = contact_public_content(SimpleNamespace(content=content))
        self.assertEqual([row['id'] for row in resolved['blocks']], ['tab'])
        actual = resolved['blocks'][0]['children'][0]['children']
        self.assertEqual([row['id'] for row in actual[0]['data']['entries']], ['b', 'a'])
        self.assertEqual(actual[1], local)
        self.assertEqual(content, before)
        directory_filter.return_value.values_list.return_value.first.return_value = None
        empty = contact_public_content(SimpleNamespace(content=content))
        self.assertEqual(empty['blocks'][0]['children'][0]['children'][0]['data']['entries'], [])
