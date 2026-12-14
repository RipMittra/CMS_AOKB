"""Employee public/private boundaries; no database required."""
from types import SimpleNamespace
from unittest.mock import patch
from django.test import SimpleTestCase
from rest_framework.test import APIRequestFactory
from .employee_directory import (PublicEmployeeDirectory, PublicEmployeeReferences, EmployeeDirectory,
                                 PublicEmployee, EmployeeRecords, EmployeeDetail, EmployeePublish, validate_fields)
from .cms_service import CmsError

class PublishedOnly:
    pk = 7
    published = {'fields': {'name': 'Публичное имя', 'position': 'Врач', 'department': 'Отделение', 'biographyHtml': '<p>Публичная биография</p>'}, 'extraBlocks': []}
    @property
    def draft(self):
        raise AssertionError('Public API must not read the draft')

class PublicEmployeeSecurityTests(SimpleTestCase):
    def test_public_list_reads_only_published_fields(self):
        with patch('pages.employee_directory.EmployeeRecord.objects.filter') as records:
            records.return_value.iterator.return_value = iter([PublishedOnly()])
            response = PublicEmployeeDirectory.as_view()(APIRequestFactory().get('/'))
            self.assertEqual(response.status_code, 200)
            item = response.data['items'][0]
            self.assertEqual(set(item), {'id', 'employeeId', 'linkUrl', 'name', 'position', 'department', 'imageUrl'})
            self.assertEqual(item['linkUrl'], '/employee/?id=7')
            self.assertEqual(records.call_args.kwargs, {'is_active': True, 'published__isnull': False})

    def test_references_read_public_records(self):
        with patch('pages.employee_directory.EmployeeRecord.objects.filter') as records:
            records.return_value.iterator.return_value = iter([PublishedOnly()])
            response = PublicEmployeeReferences.as_view()(APIRequestFactory().get('/', {'ids': '7,8'}))
            self.assertEqual(response.status_code, 200)
            self.assertNotIn('biographyHtml', response.data['items'][0])
            self.assertEqual(records.call_args.kwargs['pk__in'], [7, 8])
            self.assertTrue(records.call_args.kwargs['is_active'])
            self.assertFalse(records.call_args.kwargs['published__isnull'])

    def test_full_profile_does_not_read_draft(self):
        with patch('pages.employee_directory.EmployeeRecord.objects.filter') as records:
            records.return_value.first.return_value = PublishedOnly()
            response = PublicEmployee.as_view()(APIRequestFactory().get('/'), pk=7)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data['name'], 'Публичное имя')
            self.assertTrue(records.call_args.kwargs['is_active'])
            self.assertFalse(records.call_args.kwargs['published__isnull'])

    def test_missing_or_unpublished_profile_returns_404(self):
        with patch('pages.employee_directory.EmployeeRecord.objects.filter') as records:
            records.return_value.first.return_value = None
            response = PublicEmployee.as_view()(APIRequestFactory().get('/'), pk=7)
            self.assertEqual(response.status_code, 404)

    def test_bad_queries_rejected_before_database(self):
        for query in ({'offset': '-1'}, {'offset': '9' * 30}, {'q': 'x' * 201}, {'department': 'x' * 501}):
            self.assertEqual(PublicEmployeeDirectory.as_view()(APIRequestFactory().get('/', query)).status_code, 400)
        for ids in ('-1', '0', '7,,8', '1' * 11, 'x', ','.join(['7'] * 1001)):
            self.assertEqual(PublicEmployeeReferences.as_view()(APIRequestFactory().get('/', {'ids': ids})).status_code, 400)

    def test_public_endpoints_cannot_write(self):
        for view in (PublicEmployeeDirectory, PublicEmployeeReferences, PublicEmployee):
            self.assertEqual(view.as_view()(APIRequestFactory().post('/', {})).status_code, 405)

    def test_anonymous_cannot_read_private_records(self):
        self.assertIn(EmployeeDirectory.as_view()(APIRequestFactory().get('/', {'management': 'true'})).status_code, (401, 403))
        self.assertIn(EmployeeDetail.as_view()(APIRequestFactory().get('/'), pk=7).status_code, (401, 403))

    def test_anonymous_cannot_mutate(self):
        factory = APIRequestFactory()
        for view, request, kwargs in ((EmployeeRecords, factory.post('/', {}), {}),
                                     (EmployeeDetail, factory.patch('/', {}, format='json'), {'pk': 7}),
                                     (EmployeePublish, factory.post('/', {}), {'pk': 7})):
            self.assertIn(view.as_view()(request, **kwargs).status_code, (401, 403))

    def test_invalid_fields_rejected(self):
        for fields in ({'name': 7}, {'name': ' '}, {'name': 'Имя', 'unknown': ''}, {'name': 'Имя', 'biographyHtml': 'x' * 100001}):
            with self.assertRaises(CmsError):
                validate_fields(fields)
