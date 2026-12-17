from tempfile import TemporaryDirectory
from django.contrib.auth.models import Group, User
from django.test import TestCase, override_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from .services.parser import OID, NsiError
from .services.importer import stage
from .services.comparison import activate, preview, review_match
from .models import NsiVersionMatch
from .repository import search, resolve_current
from .test_parser import SAMPLE, HEADER

class NsiIntegrationTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        settings = override_settings(CMS_PRIVATE_SOURCE_ROOT=self.temp.name+'/private',
                                     MEDIA_ROOT=self.temp.name+'/media')
        settings.enable()
        self.addCleanup(settings.disable)
        self.admin = User.objects.create_user(username='nsi-admin')
        self.admin.groups.add(Group.objects.get_or_create(name='Administrator')[0])
        self.editor = User.objects.create_user(username='nsi-editor')
        self.editor.groups.add(Group.objects.get_or_create(name='Editor')[0])
        self.client = APIClient()

    def stage(self, version='2.10', body=SAMPLE):
        return stage(body.encode(), 'source.csv', OID, version, self.admin)[0]

    def test_stage_activate_search_and_duplicate(self):
        first = self.stage()
        self.assertEqual(search().count(), 0)
        self.assertEqual(self.stage().pk, first.pk)
        with self.assertRaises(NsiError):
            self.stage(body=SAMPLE.replace('Исследование','Другое'))
        activate(first.pk, None)
        self.assertEqual(search('A04.10.002').count(),1)
        self.assertEqual(search(status='all').count(),3)
        self.assertEqual(search('1').count(),1)
        self.assertEqual(activate(first.pk, None).pk, first.pk)

    def test_version_change_does_not_change_old_record(self):
        old = self.stage(); activate(old.pk,None)
        record = old.medical_services.get(external_id=1)
        new = self.stage('2.11', SAMPLE.replace('Исследование','Новое название'))
        self.assertEqual(preview(new)['counts']['review'],1)
        with self.assertRaises(NsiError):
            activate(new.pk,None)
        activate(new.pk,old.pk)
        self.assertIsNone(resolve_current(record))
        match=NsiVersionMatch.objects.get(old_record=record,target_version=new)
        self.assertEqual(match.state,'review')
        review_match(match.pk,'approve',match.new_record_id,'Проверено',self.admin)
        self.assertEqual(resolve_current(record).name,'Новое название')
        record.refresh_from_db()
        self.assertEqual(record.name,'Исследование')

    def test_api_editor_cannot_import_admin_can(self):
        self.client.force_authenticate(self.editor)
        url='/api/cms/nsi/import/'
        def upload():
            return self.client.post(url, {'oid':OID,'version':'2.10',
                'file':SimpleUploadedFile('source.csv',SAMPLE.encode())},format='multipart')
        self.assertEqual(upload().status_code,403)
        self.client.force_authenticate(self.admin)
        response=upload()
        self.assertEqual(response.status_code,201)
        pk=response.data['id']
        response=self.client.post(f'/api/cms/nsi/versions/{pk}/activate/',
                     {'confirmed':True,'expected_active_version_id':None},format='json')
        self.assertEqual(response.status_code,200)
        self.client.force_authenticate(self.editor)
        response=self.client.get('/api/cms/nsi/medical-services/?limit=1&status=all')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data['total'],3)
        self.assertEqual(response.data['next_offset'],1)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/cms/nsi/medical-services/').status_code,401)

    def test_historical_gap_needs_review(self):
        first=self.stage(); activate(first.pk,None)
        record=first.medical_services.get(external_id=1)
        second=self.stage('2.11', HEADER+'4;A04.10.002;Другой ID;1;\n')
        activate(second.pk,first.pk)
        third=self.stage('2.12')
        activate(third.pk,second.pk)
        match=NsiVersionMatch.objects.get(old_record=record,target_version=third)
        self.assertEqual(match.state,'review')
        self.assertIsNone(resolve_current(record))
