"""R7 integration tests; run only on a separate Django test database."""
import uuid
from datetime import date
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from . import models as m
from .management.commands.reset_legacy_services import (
    TARGETS, OP_SCOPE, apply_reset, build_plan, find_references, protected_snapshot, digest,
)
from .price_resolver import effective_revision, legacy_prices_allowed
from .service_readiness import assess


class R7ResetTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='r7')
        self.category = m.ServiceCategory.objects.create(title='Категория', slug='category')
        self.service = m.Service.objects.create(title='Старая услуга', slug='old-service')
        self.service.categories.add(self.category)
        self.variant = m.ServiceVariant.objects.create(service=self.service, title='Вариант')
        self.location = m.ServiceLocation.objects.create(service=self.service, unit_label='Место')
        self.location.variants.add(self.variant)
        self.pub = m.ServicePublication.objects.create(service=self.service, title='Публикация',
            slug=self.service.slug, source_revision=1, published_at=timezone.now())
        self.revision = m.PriceListRevision.objects.create(title='Старая редакция',
            source_url='https://aokb28.su/', valid_from=date(2000,1,1), confirmed_at=timezone.now())
        self.item = m.PriceItem.objects.create(revision=self.revision, title='Тариф', amount='100.00')
        self.page = m.Page.objects.create(title='Сохранить', slug='keep', created_by=self.user)
        self.operation('/api/cms/services/')
        self.operation('/api/cms/service-categories/')
        self.expected = {'source_sha256':'a'*64,
                         'ids': {model.__name__: sorted(str(x) for x in model.objects.values_list('pk',flat=True)) for model in TARGETS},
                         'service_operation_ids': sorted(str(x) for x in m.CmsOperation.objects.filter(OP_SCOPE).values_list('pk',flat=True))}

    def operation(self, resource):
        return m.CmsOperation.objects.create(user=self.user, operation_id=uuid.uuid4(),
            method='POST', resource=resource, payload_hash='a'*64)

    def plan(self):
        return build_plan('aokb_r7_test', self.expected)

    def test_exact_plan_and_preservation(self):
        before = digest(protected_snapshot())
        plan = self.plan()
        self.assertEqual(plan['delete']['Service'],1)
        self.assertEqual(plan['delete']['CmsOperation (services/prices)'],1)
        self.assertFalse(plan['references'])
        self.assertTrue(m.Service.objects.exists())
        apply_reset()
        self.assertTrue(self.plan()['already_empty'])
        self.assertEqual(before,digest(protected_snapshot()))
        self.assertTrue(m.ServiceCategory.objects.filter(pk=self.category.pk).exists())
        self.assertTrue(m.Page.objects.filter(pk=self.page.pk).exists())
        self.assertFalse(m.Service.categories.through.objects.exists())
        self.assertFalse(m.ServiceLocation.variants.through.objects.exists())

    def test_new_legacy_row_rejected(self):
        m.Service.objects.create(title='Не из дампа',slug='extra')
        with self.assertRaises(CommandError): self.plan()

    def test_new_position_rejected(self):
        m.PricePosition.objects.create()
        with self.assertRaises(CommandError): self.plan()

    def test_fingerprint_changes_after_edit(self):
        first=self.plan()['confirmation']
        m.Service.objects.filter(pk=self.service.pk).update(title='Изменено')
        self.assertNotEqual(first,self.plan()['confirmation'])

    def test_reference_to_old_path_reported(self):
        m.Page.objects.filter(pk=self.page.pk).update(content={'url':'/services/old-service?x=1'})
        self.assertIn({'model':'Page','id':str(self.page.pk)},self.plan()['references'])

    def test_reference_to_id_reported(self):
        m.Page.objects.filter(pk=self.page.pk).update(content={'id':self.service.pk.hex})
        self.assertIn({'model':'Page','id':str(self.page.pk)},self.plan()['references'])

    def test_catalog_route_not_flagged(self):
        m.Page.objects.filter(pk=self.page.pk).update(content={'url':'/services/'})
        self.assertFalse(self.plan()['references'])

    @override_settings(CMS_REQUIRE_CLASSIFIED_SERVICES=True)
    def test_strict_mode_rejects_unclassified_create_and_legacy_publication(self):
        self.user.groups.add(Group.objects.get_or_create(name='Editor')[0])
        client=APIClient()
        client.force_authenticate(self.user)
        response=client.post('/api/cms/services/',{
            'operation_id':str(uuid.uuid4()),'client_id':str(uuid.uuid4()),
            'draft':{'title':'Без типа','slug':'no-type','content':{'schemaVersion':2,'blocks':[]}}
        },format='json')
        self.assertEqual(response.status_code,400,response.data)
        self.assertFalse(assess(self.service)['checks_passed'])
        self.assertIsNone(effective_revision())
        self.assertFalse(legacy_prices_allowed(self.pub,self.revision))

    def test_existing_role_permissions_survive_post_migrate(self):
        from django.apps import apps
        from django.contrib.auth.models import Permission
        from .signals import create_user_groups
        group, _ = Group.objects.get_or_create(name='Editor')
        permission = Permission.objects.get(content_type__app_label='pages', codename='change_priceitem')
        group.permissions.add(permission)
        before = set(group.permissions.values_list('pk',flat=True))
        create_user_groups(apps.get_app_config('pages'))
        self.assertEqual(before,set(group.permissions.values_list('pk',flat=True)))
