import uuid
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient
from .models import MedicalCenter, MedicalDepartment


class MedicalDirectoryTests(TestCase):
    def setUp(self):
        self.editor=User.objects.create_user('directory-editor')
        self.editor.groups.add(Group.objects.get_or_create(name='Editor')[0])
        self.client=APIClient()
        self.client.force_authenticate(self.editor)
        self.center=MedicalCenter.objects.create(title='Center',slug='center')
        self.department=MedicalDepartment.objects.create(title='Department',slug='department',center=self.center,hours='24/7')
        self.url=f'/api/cms/medical-centers/{self.center.pk}/'

    def test_read_save_replay_conflict_and_no_publication(self):
        result=self.client.get(self.url)
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.data['departments'][0]['center_id'],str(self.center.pk))
        payload={'operation_id':str(uuid.uuid4()),'expected_revision':1,'changes':{'title':'Updated'}}
        saved=self.client.patch(self.url,payload,format='json')
        self.assertEqual(saved.status_code,200,saved.data)
        self.assertEqual(saved.data['draft_revision'],2)
        replay=self.client.patch(self.url,payload,format='json')
        self.assertEqual(replay.status_code,200)
        self.assertEqual(replay['Idempotency-Replayed'],'true')
        self.assertEqual(replay.data,saved.data)
        stale={**payload,'operation_id':str(uuid.uuid4())}
        self.assertEqual(self.client.patch(self.url,stale,format='json').status_code,409)
        self.center.refresh_from_db()
        self.assertEqual(self.center.published_snapshot,{})
        self.assertEqual(self.center.published_revision,0)
        self.assertEqual(self.center.title,'Updated')

    def test_department_save_and_protected_fields(self):
        url=f'/api/cms/medical-departments/{self.department.pk}/'
        payload={'operation_id':str(uuid.uuid4()),'expected_revision':1,'changes':{'hours':'08:00–18:00'}}
        saved=self.client.patch(url,payload,format='json')
        self.assertEqual(saved.status_code,200,saved.data)
        self.assertEqual(saved.data['hours'],'08:00–18:00')
        payload.update(operation_id=str(uuid.uuid4()),expected_revision=2,changes={'center_id':str(uuid.uuid4())})
        self.assertEqual(self.client.patch(url,payload,format='json').status_code,400)
        self.department.refresh_from_db()
        self.assertEqual(self.department.center_id,self.center.pk)

    def test_roles_and_unsafe_content(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code,401)
        author=User.objects.create_user('directory-author')
        author.groups.add(Group.objects.get_or_create(name='Author')[0])
        self.client.force_authenticate(author)
        self.assertEqual(self.client.get(self.url).status_code,403)
        self.client.force_authenticate(self.editor)
        payload={'operation_id':str(uuid.uuid4()),'expected_revision':1,'changes':{'content':{'schemaVersion':2,'blocks':[{'id':'bad','type':'catalog','data':{},'style':{}}]}}}
        self.assertEqual(self.client.patch(self.url,payload,format='json').status_code,400)
        self.center.refresh_from_db()
        self.assertEqual(self.center.draft_revision,1)

    def test_pilot_retry_keeps_existing_editor_changes(self):
        import io
        call_command('seed_centers_pilot',apply=True,stdout=io.StringIO())
        row=MedicalCenter.objects.get(slug='perinatalnyy-centr')
        row.title='Editorial title'
        row.save()
        call_command('seed_centers_pilot',apply=True,stdout=io.StringIO())
        row.refresh_from_db()
        self.assertEqual(row.title,'Editorial title')
        self.assertEqual(row.departments.count(),2)
