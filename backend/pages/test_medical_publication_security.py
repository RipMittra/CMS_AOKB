"""Focused permission, request integrity and publication isolation checks."""
import uuid
from django.contrib.auth.models import Group, User
from django.test import TestCase
from rest_framework.test import APIClient
from .models import MedicalCenter, MedicalDepartment


class MedicalPublicationSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('publisher')
        self.user.groups.add(Group.objects.get_or_create(name='Editor')[0])
        self.center = MedicalCenter.objects.create(title='Center', slug='center')
        self.department = MedicalDepartment.objects.create(title='Department', slug='department', center=self.center)
        self.url = f'/api/cms/medical-centers/{self.center.pk}/publish/'
        self.payload = dict(operation_id=str(uuid.uuid4()), expected_revision=1, expected_published_revision=0)
        self.client = APIClient()

    def test_auth_role_and_csrf(self):
        self.assertEqual(self.client.post(self.url, self.payload, format='json').status_code, 401)
        author = User.objects.create_user('author')
        self.client.force_authenticate(author)
        self.assertEqual(self.client.post(self.url, self.payload, format='json').status_code, 403)
        strict = APIClient(enforce_csrf_checks=True)
        strict.force_login(self.user)
        self.assertEqual(strict.post(self.url, self.payload, format='json').status_code, 403)
        self.center.refresh_from_db()
        self.assertEqual(self.center.published_revision, 0)

    def test_tampering_stale_revision_and_parent(self):
        self.client.force_authenticate(self.user)
        for payload in [dict(self.payload, published_snapshot={'title': 'Injected'}),
                        dict(self.payload, expected_revision=True)]:
            self.assertEqual(self.client.post(self.url, payload, format='json').status_code, 400)
        self.assertEqual(self.client.post(self.url, dict(self.payload, expected_revision=2), format='json').status_code, 409)
        url = f'/api/cms/medical-departments/{self.department.pk}/publish/'
        self.assertEqual(self.client.post(url, self.payload, format='json').status_code, 409)
        self.department.refresh_from_db()
        self.assertEqual(self.department.published_snapshot, {})

    def test_replay_snapshot_isolation_and_role_revocation(self):
        self.client.force_authenticate(self.user)
        result = self.client.post(self.url, self.payload, format='json')
        self.assertEqual(result.status_code, 200, result.data)
        self.center.refresh_from_db()
        original = self.center.published_snapshot
        self.center.title = 'New draft'
        self.center.draft_revision = 2
        self.center.save()
        replay = self.client.post(self.url, self.payload, format='json')
        self.assertEqual(replay.data, result.data)
        self.assertEqual(replay['Idempotency-Replayed'], 'true')
        self.assertEqual(self.client.post(self.url, dict(self.payload, expected_revision=2), format='json').status_code, 409)
        self.center.refresh_from_db()
        self.assertEqual(self.center.published_snapshot, original)
        self.assertEqual(self.center.published_revision, 1)
        self.department.refresh_from_db()
        self.assertEqual(self.department.published_revision, 0)
        self.user.groups.clear()
        self.assertEqual(self.client.post(self.url, self.payload, format='json').status_code, 403)
