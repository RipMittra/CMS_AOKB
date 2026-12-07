import io
from django.core.management import call_command, CommandError
from django.test import TestCase
from .models import MedicalCenter, MedicalDepartment, PagePublication
from .management.commands.seed_centers_pilot import load_pilot


class CentersBatchSafetyTests(TestCase):
    def test_fixed_batch_only_and_preview_does_not_write(self):
        with self.assertRaises(CommandError):
            load_pilot('../../outside')
        call_command('seed_centers_pilot',batch='territorial',stdout=io.StringIO())
        self.assertEqual(MedicalCenter.objects.count(),0)
        self.assertEqual(MedicalDepartment.objects.count(),0)

    def test_retry_preserves_edits_and_never_publishes(self):
        call_command('seed_centers_pilot',batch='territorial',apply=True,stdout=io.StringIO())
        center=MedicalCenter.objects.get()
        center.title='Editorial change'
        center.save()
        call_command('seed_centers_pilot',batch='territorial',apply=True,stdout=io.StringIO())
        center.refresh_from_db()
        self.assertEqual(center.title,'Editorial change')
        self.assertEqual(MedicalCenter.objects.count(),1)
        self.assertEqual(MedicalDepartment.objects.count(),2)
        self.assertEqual(center.published_revision,0)
        self.assertFalse(MedicalDepartment.objects.exclude(published_revision=0).exists())
        self.assertFalse(PagePublication.objects.exists())

    def test_conflict_rolls_back_entire_batch(self):
        department=load_pilot('territorial')['centers'][0]['departments'][1]
        unrelated=MedicalCenter.objects.create(title='Existing center',slug='existing')
        MedicalDepartment.objects.create(center=unrelated,title='Existing department',slug='existing',source_url=department['source_url'])
        with self.assertRaises(CommandError):
            call_command('seed_centers_pilot',batch='territorial',apply=True,stdout=io.StringIO())
        self.assertEqual(MedicalCenter.objects.count(),1)
        self.assertEqual(MedicalDepartment.objects.count(),1)
