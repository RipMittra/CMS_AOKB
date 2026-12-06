import copy
import uuid
from django.test import TestCase
from rest_framework.test import APIClient
from .test_cms_api import user, creation
from .models import MedicalCenter, MedicalDepartment, Page, PagePublication
from .medical_units_api import publish_unit
from .cms_service import write_draft, change_publication, CmsError


class MedicalPagePublicationSecurityTests(TestCase):
    def setUp(self):
        self.editor = user('directory-page-editor', 'Editor')
        self.center = MedicalCenter.objects.create(title='Center', slug='center')
        publish_unit(self.editor, MedicalCenter, self.center.pk, dict(operation_id=str(uuid.uuid4()), expected_revision=1, expected_published_revision=0))
        self.center.refresh_from_db()
        self.entry = dict(id='center-block', type='catalogEntry', name='Center',
            data=dict(title='Center', unitSummary='', directoryId=str(self.center.pk), directoryRevision=1, directoryPublishedRevision=1),
            style={}, responsive={}, children=[])
        self.document = dict(schemaVersion=2, blocks=[dict(id='catalog', type='catalog', name='Catalog', data={}, style={}, responsive={}, children=[self.entry])])
        self.page, _, _ = write_draft(self.editor, creation(content=self.document))

    def publish(self, version=0):
        return change_publication(self.editor, self.page['id'], dict(operation_id=str(uuid.uuid4()), expected_revision=1, expected_publication_version=version))

    def test_private_snapshot_endpoint_never_returns_draft(self):
        url = f'/api/cms/medical-centers/{self.center.pk}/published/'
        client = APIClient()
        self.assertEqual(client.get(url).status_code, 401)
        author = user('directory-page-author')
        client.force_authenticate(author)
        self.assertEqual(client.get(url).status_code, 403)
        self.center.title = 'Private draft'
        self.center.draft_revision = 2
        self.center.save()
        client.force_authenticate(self.editor)
        result = client.get(url)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data['title'], 'Center')
        self.assertNotIn('Private draft', str(result.data))

    def test_forged_version_and_content_cannot_replace_page_snapshot(self):
        self.publish()
        original = copy.deepcopy(PagePublication.objects.get(page_id=self.page['id']).content)
        for key, value in [('title', 'Unapproved'), ('directoryPublishedRevision', 999)]:
            document = copy.deepcopy(self.document)
            document['blocks'][0]['children'][0]['data'][key] = value
            Page.objects.filter(pk=self.page['id']).update(content=document)
            with self.assertRaises(CmsError) as error:
                self.publish(version=1)
            self.assertEqual(error.exception.code, 'directory_content_mismatch')
            self.assertEqual(PagePublication.objects.get(page_id=self.page['id']).content, original)

    def test_wrong_parent_is_rejected(self):
        other = MedicalCenter.objects.create(title='Other', slug='other')
        detail = MedicalDepartment.objects.create(title='Department', slug='department', center=other)
        publish_unit(self.editor, MedicalCenter, other.pk, dict(operation_id=str(uuid.uuid4()), expected_revision=1, expected_published_revision=0))
        publish_unit(self.editor, MedicalDepartment, detail.pk, dict(operation_id=str(uuid.uuid4()), expected_revision=1, expected_published_revision=0))
        self.entry['children'] = [dict(id='detail', type='catalogDetail', name='Department', data=dict(title='Department', unitSummary='', unitHours='', directoryId=str(detail.pk), directoryRevision=1, directoryPublishedRevision=1), style={}, responsive={}, children=[])]
        Page.objects.filter(pk=self.page['id']).update(content=self.document)
        with self.assertRaises(CmsError) as error:
            self.publish()
        self.assertEqual(error.exception.code, 'directory_parent_mismatch')
        self.assertFalse(PagePublication.objects.filter(page_id=self.page['id']).exists())

    def test_unpublished_and_removed_source_are_rejected(self):
        draft = MedicalCenter.objects.create(title='Draft', slug='draft')
        self.entry['data']['directoryId'] = str(draft.pk)
        for ident in [str(draft.pk), str(uuid.uuid4())]:
            self.entry['data']['directoryId'] = ident
            Page.objects.filter(pk=self.page['id']).update(content=self.document)
            with self.assertRaises(CmsError) as error:
                self.publish()
            self.assertEqual(error.exception.code, 'directory_not_published')
        self.assertFalse(PagePublication.objects.filter(page_id=self.page['id']).exists())

    def test_nonempty_approved_content_survives_page_roundtrip_and_later_draft(self):
        from .medical_units_api import update_unit
        content = {'schemaVersion': 2, 'blocks': [
            dict(id='source-text', type='text', data={'descriptionHtml':'<p>Approved description</p>'}, style={}),
            dict(id='source-staff', type='employees', data={'title':'Staff','items':[{'id':'doctor-1','name':'Doctor','position':'Specialist'}]}, style={}),
        ]}
        update_unit(self.editor, MedicalCenter, self.center.pk, dict(operation_id=str(uuid.uuid4()), expected_revision=1, changes={'content':content}))
        publish_unit(self.editor, MedicalCenter, self.center.pk, dict(operation_id=str(uuid.uuid4()), expected_revision=2, expected_published_revision=1))
        self.center.refresh_from_db()
        approved = self.center.published_snapshot['content']['blocks']
        self.entry['children'] = copy.deepcopy(approved)
        self.entry['children'][0]['id'] = 'page-text'
        self.entry['children'][1]['id'] = 'page-staff'
        self.entry['data'].update(directoryRevision=2, directoryPublishedRevision=2)
        Page.objects.filter(pk=self.page['id']).update(content=self.document)
        self.publish()
        frozen = copy.deepcopy(PagePublication.objects.get(page_id=self.page['id']).content)
        update_unit(self.editor, MedicalCenter, self.center.pk, dict(operation_id=str(uuid.uuid4()), expected_revision=2, changes={'title':'Private new title'}))
        self.assertEqual(PagePublication.objects.get(page_id=self.page['id']).content, frozen)
        self.publish(version=1)  # Unpublished directory changes do not invalidate the approved source.
        publish_unit(self.editor, MedicalCenter, self.center.pk, dict(operation_id=str(uuid.uuid4()), expected_revision=3, expected_published_revision=2))
        with self.assertRaises(CmsError) as error:
            self.publish(version=2)
        self.assertEqual(error.exception.code, 'directory_content_mismatch')
        self.assertEqual(PagePublication.objects.get(page_id=self.page['id']).content, frozen)
