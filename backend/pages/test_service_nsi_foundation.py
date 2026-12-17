"""Foundation tests; no new API or migration of actual records is implied."""
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from nsi.models import NsiDictionary, NsiDictionaryVersion, NsiMedicalService
from .models import (
    PriceImport, PriceImportRow, PriceItem, PriceListRevision, PricePosition,
    Service, ServicePriceLink, ServicePublication, ServicePublicationPriceLink,
    ServiceVariant,
)


class ServiceNsiFoundationTests(TestCase):
    def setUp(self):
        self.actor = get_user_model().objects.create_user(username='foundation-test')
        dictionary = NsiDictionary.objects.create(oid='test.oid', name='Test')
        self.version = NsiDictionaryVersion.objects.create(
            dictionary=dictionary, version='1', checksum='a' * 64, source_file='nsi/test.csv')
        self.nsi = NsiMedicalService.objects.create(
            version=self.version, external_id=1, code='A04.10.002',
            normalized_code='A04.10.002', name='Test', is_active=True)
        self.revision = PriceListRevision.objects.create(title='Test', source_url='https://example.com/')
        self.position = PricePosition.objects.create()
        self.service = Service.objects.create(title='Test', slug='foundation-test')

    def price(self, **kwargs):
        return PriceItem.objects.create(
            revision=self.revision, title='Test', code='A04.10.002',
            amount=Decimal('123.45'), **kwargs)

    def test_legacy_rows_can_still_be_saved(self):
        price = self.price()
        self.assertIsNone(price.nsi_id)
        self.assertIsNone(price.position_id)
        self.assertIsNone(price.service_type)
        self.assertIsNone(self.service.service_type)
        self.assertEqual(self.revision.draft_revision, 1)

    def test_type_nsi_constraints(self):
        for invalid in (
            {'service_type': 'medical'},
            {'service_type': 'nonmedical', 'nsi': self.nsi},
            {'nsi': self.nsi},
            {'service_type': 'invalid'},
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    self.price(**invalid)
        self.price(service_type='medical', nsi=self.nsi, position=self.position)
        self.price(service_type='nonmedical')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Service.objects.create(title='Test 2', slug='test-2', service_type='medical')

    def test_one_position_per_revision_but_many_revisions(self):
        self.price(position=self.position, service_type='medical', nsi=self.nsi)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.price(position=self.position, service_type='medical', nsi=self.nsi)
        other = PriceListRevision.objects.create(title='Other', source_url='https://example.com/')
        PriceItem.objects.create(revision=other, position=self.position, title='Test',
                                 amount=Decimal('150.00'), service_type='medical', nsi=self.nsi)
        with self.assertRaises(ProtectedError):
            self.position.delete()
        with self.assertRaises(ProtectedError):
            self.nsi.delete()

    def test_draft_and_published_links_are_separate(self):
        variant = ServiceVariant.objects.create(service=self.service, title='Original')
        link = ServicePriceLink.objects.create(service=self.service, position=self.position)
        link.variants.add(variant)
        publication = ServicePublication.objects.create(
            service=self.service, title=self.service.title, slug=self.service.slug,
            source_revision=1, published_at=timezone.now(), price_schema_version=2,
            service_type='medical', published_nsi=self.nsi, published_code=self.nsi.code)
        published = ServicePublicationPriceLink.objects.create(
            publication=publication, position=self.position,
            frozen_variant_ids=[str(variant.pk)], frozen_variant_labels=['Original'])
        variant.title = 'New draft'
        variant.save()
        link.delete()
        published.refresh_from_db()
        self.assertEqual(published.frozen_variant_labels, ['Original'])
        self.assertEqual(published.position_id, self.position.pk)

    def test_import_staging_checks(self):
        job = PriceImport.objects.create(
            source_file='prices/test.csv', checksum='b' * 64, source_type='csv',
            created_by=self.actor, pinned_nsi_version=self.version)
        row = PriceImportRow.objects.create(
            price_import=job, ordinal=1, raw_amount='uncertain')
        self.assertIsNone(row.amount)
        with self.assertRaises(ValueError):
            _ = job.source_file.url
        with self.assertRaises(IntegrityError), transaction.atomic():
            PriceImportRow.objects.create(price_import=job, ordinal=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            PriceImportRow.objects.filter(pk=row.pk).update(status='verified')
        PriceImportRow.objects.filter(pk=row.pk).update(
            status='verified', amount=Decimal('12.30'), title='Test', code=self.nsi.code,
            service_type='medical', selected_nsi=self.nsi, verified_by=self.actor,
            verified_at=timezone.now())
        row.refresh_from_db()
        self.assertEqual(row.amount, Decimal('12.30'))
        self.assertEqual(row.raw_amount, 'uncertain')
