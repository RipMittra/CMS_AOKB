from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from .models import NsiDictionary, NsiDictionaryVersion, NsiMedicalService, NsiVersionMatch


class NsiFoundationTests(TestCase):
    def setUp(self):
        self.dictionary = NsiDictionary.objects.create(oid='test.oid', name='Test')
        self.version = self.make_version(self.dictionary, '1')

    def make_version(self, dictionary, number):
        return NsiDictionaryVersion.objects.create(
            dictionary=dictionary, version=number, checksum='a' * 64,
            source_file='nsi/test.csv', status='validated')

    def record(self, version, external_id=1):
        return NsiMedicalService.objects.create(
            version=version, external_id=external_id, code='A04.10.002',
            normalized_code='A04.10.002', name='Test', is_active=True)

    def test_external_id_unique_per_version_not_per_code(self):
        old = self.record(self.version)
        self.record(self.version, external_id=2)  # historical code duplication allowed
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.record(self.version)
        new_version = self.make_version(self.dictionary, '2')
        new = self.record(new_version)
        self.assertNotEqual(old.pk, new.pk)
        with self.assertRaises(ProtectedError):
            self.version.delete()

    def test_version_number_unique_per_dictionary(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_version(self.dictionary, '1')

    def test_active_version_must_belong_to_dictionary(self):
        other = NsiDictionary.objects.create(oid='test.other', name='Other')
        self.dictionary.active_version = self.make_version(other, '1')
        with self.assertRaises(ValidationError):
            self.dictionary.full_clean()

    def test_version_match_validates_target(self):
        old = self.record(self.version)
        v2 = self.make_version(self.dictionary, '2')
        v3 = self.make_version(self.dictionary, '3')
        match = NsiVersionMatch(old_record=old, target_version=v2,
                                new_record=self.record(v3), state='exact')
        with self.assertRaises(ValidationError):
            match.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            NsiVersionMatch.objects.create(old_record=old, target_version=v2, state='exact')

    def test_private_source_has_no_public_url(self):
        with self.assertRaises(ValueError):
            _ = self.version.source_file.url
