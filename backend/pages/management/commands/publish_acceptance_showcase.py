import os
import uuid
from copy import deepcopy

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from rest_framework.test import APIRequestFactory, force_authenticate

from ...cms_service import change_publication, set_home_page, write_draft
from ...medical_units_api import publish_unit
from ...models import MedicalCenter, MedicalDepartment, Page, PagePublication, Service, ServicePublication, SiteConfiguration
from ...service_publication import ServicePublish
from ...service_readiness import assess


def operation():
    return str(uuid.uuid4())


class Command(BaseCommand):
    help = 'Publish the selected demonstration pages in a fresh acceptance database.'

    @transaction.atomic
    def handle(self, *args, **options):
        if (connection.settings_dict['NAME'] != 'aokb_acceptance'
                or connection.settings_dict['HOST'] != 'db' or os.environ.get('CMS_ACCEPTANCE_IMPORT') != '1'):
            raise CommandError('Showcase publication is available only in the Docker acceptance database.')
        if PagePublication.objects.exists() or ServicePublication.objects.exists():
            raise CommandError('Existing publications were preserved. Start with a fresh demonstration database.')

        group, _ = Group.objects.get_or_create(name='Administrator')
        actor = get_user_model().objects.create_user(username=f'showcase-{uuid.uuid4().hex}')
        actor.groups.add(group)

        def publish(page):
            change_publication(actor, page.pk, dict(operation_id=operation(),
                expected_revision=page.draft_revision, expected_publication_version=0))

        roots = {slug: Page.objects.get(slug=slug, parent=None) for slug in
                 ('home', 'patients', 'for-specialists', 'about', 'services', 'contacts', 'centers')}
        site, _ = SiteConfiguration.objects.get_or_create(pk=1)
        home = roots['home']
        set_home_page(actor, home.pk, dict(operation_id=operation(), expected_revision=home.draft_revision,
            expected_publication_version=0, expected_structure_version=site.structure_version))
        for slug in ('patients', 'for-specialists', 'about', 'services', 'contacts'):
            publish(roots[slug])

        centers = roots['centers']
        document = deepcopy(centers.content)
        for catalog in (block for block in document['blocks'] if block['type'] == 'catalog'):
            for center in catalog['children']:
                if not center['data'].get('directoryId'):
                    continue
                linked = [(center, MedicalCenter)] + [(block, MedicalDepartment) for block in center['children']
                                                       if block['type'] == 'catalogDetail']
                for block, model in linked:
                    row = model.objects.get(pk=block['data']['directoryId'])
                    result, _ = publish_unit(actor, model, row.pk, dict(operation_id=operation(),
                        expected_revision=row.draft_revision, expected_published_revision=row.published_revision))
                    block['data'].update(title=row.title, unitSummary=row.summary,
                        directoryPublishedRevision=result['published_revision'], keepPageDescription=True)
                    if model is MedicalDepartment:
                        block['data']['unitHours'] = row.hours
        write_draft(actor, dict(operation_id=operation(), expected_revision=centers.draft_revision,
                    changes={'content': document}), centers.pk)
        centers.refresh_from_db()
        publish(centers)

        for root, slugs in {
            'patients': ('demo-2', 'demo-3', 'demo-4', 'demo-5', 'demo-6', 'demo-7'),
            'for-specialists': ('demo-11', 'demo-12', 'demo-13', 'demo-14'),
            'about': ('demo-16', 'demo-19', 'demo-24'),
        }.items():
            for slug in slugs:
                publish(Page.objects.get(slug=slug, parent=roots[root]))

        factory = APIRequestFactory()
        for slug in ('cardiologist-consultation', 'abdominal-ultrasound', 'thyroid-ultrasound'):
            service = Service.objects.get(slug=slug)
            review = assess(service)
            if not review['checks_passed']:
                raise CommandError(f'Service is not ready: {slug}')
            request = factory.post('/', dict(operation_id=operation(), expected_publication_version=0,
                expected_revision=service.draft_revision, review_fingerprint=review['review_fingerprint']), format='json')
            force_authenticate(request, user=actor)
            response = ServicePublish.as_view()(request, pk=service.pk)
            if response.status_code != 200:
                raise CommandError(f'Could not publish service: {slug}')

        actor.is_active = False
        actor.save(update_fields=['is_active'])
        self.stdout.write('Showcase published: home, six sections, thirteen materials and three services.')
