import copy
import uuid
from django.contrib.auth.models import Group, User
from django.test import TestCase
from rest_framework.test import APIClient
from .models import MedicalCenter, CmsOperation, PagePublication
from .medical_units_api import publish_unit
from .medical_page_publication import check_directory_publication
from .cms_service import CmsError


class MedicalReadinessSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('readiness-editor')
        self.user.groups.add(Group.objects.get_or_create(name='Editor')[0])
        self.center = MedicalCenter.objects.create(title='Approved center', slug='readiness-center')
        publish_unit(self.user, MedicalCenter, self.center.pk, dict(operation_id=str(uuid.uuid4()), expected_revision=1, expected_published_revision=0))
        self.center.refresh_from_db()
        self.entry = dict(id='entry', type='catalogEntry', data=dict(title='Approved center', directoryId=str(self.center.pk), directoryRevision=1, directoryPublishedRevision=1), style={}, children=[])
        self.document = dict(schemaVersion=2, blocks=[dict(id='catalog', type='catalog', data={}, style={}, children=[self.entry])])
        self.url = '/api/cms/medical-directory/readiness/'
        self.client = APIClient()

    def test_auth_role_and_csrf_are_required(self):
        self.assertEqual(self.client.post(self.url, {'content':self.document}, format='json').status_code, 401)
        author = User.objects.create_user('readiness-author')
        author.groups.add(Group.objects.get_or_create(name='Author')[0])
        self.client.force_authenticate(author)
        self.assertEqual(self.client.post(self.url, {'content':self.document}, format='json').status_code, 403)
        strict = APIClient(enforce_csrf_checks=True)
        strict.force_login(self.user)
        self.assertEqual(strict.post(self.url, {'content':self.document}, format='json').status_code, 403)

    def test_assessment_does_not_write_or_expose_new_directory_draft(self):
        self.center.title = 'PRIVATE_DRAFT_MARKER'
        self.center.draft_revision = 2
        self.center.save()
        before = CmsOperation.objects.count()
        self.client.force_authenticate(self.user)
        response = self.client.post(self.url, {'content':self.document}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['blocking_count'], 0)
        self.assertEqual(response.data['records'][0]['common_state'], 'new_draft')
        self.assertNotIn('PRIVATE_DRAFT_MARKER', str(response.data))
        self.assertEqual(CmsOperation.objects.count(), before)
        self.assertFalse(PagePublication.objects.exists())
        self.center.refresh_from_db()
        self.assertEqual(self.center.draft_revision, 2)
        self.assertEqual(self.center.published_revision, 1)

    def test_tampered_content_and_version_match_publication_rejection(self):
        self.client.force_authenticate(self.user)
        for key, value in [('title','Unapproved'), ('directoryPublishedRevision',999)]:
            doc = copy.deepcopy(self.document)
            doc['blocks'][0]['children'][0]['data'][key] = value
            response = self.client.post(self.url, {'content':doc}, format='json')
            self.assertEqual(response.status_code, 200)
            row = response.data['records'][0]
            self.assertEqual(row['state'], 'update_required')
            self.assertEqual(response.data['blocking_count'], 1)
            with self.assertRaises(CmsError) as error:
                check_directory_publication(doc)
            self.assertEqual(error.exception.code, row['code'])
        response = self.client.post(self.url, {'content':self.document, 'publish':True}, format='json')
        self.assertEqual(response.status_code, 400)
