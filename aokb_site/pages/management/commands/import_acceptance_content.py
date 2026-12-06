"""Explicit first-load only. No account imports and no publication side effects."""
import json
import os
import sys
import tempfile
from pathlib import Path
from django.conf import settings
from django.core.management import BaseCommand, CommandError, call_command
from django.db import connection, transaction
from pages.models import Page, Service, ServiceCategory, MedicalCenter, MedicalDepartment, MediaAsset, PriceListRevision, PagePublication, ServicePublication
from pages.page_document import normalize_document

ALLOWED = {'pages.page','pages.servicecategory','pages.service','pages.servicevariant',
           'pages.servicelocation','pages.medicalcenter','pages.medicaldepartment'}

class Command(BaseCommand):
    help = 'Load reviewed demo drafts into an empty isolated Docker acceptance database.'

    def handle(self, *args, **options):
        cfg=settings.DATABASES['default']
        if (cfg['NAME'] != 'aokb_acceptance' or cfg['HOST'] != 'db'
                or os.environ.get('CMS_ACCEPTANCE_IMPORT') != '1'):
            raise CommandError('Restricted to the isolated Docker acceptance database.')
        raw=sys.stdin.read(8_000_001)
        if len(raw)>8_000_000:
            raise CommandError('Demo package is too large.')
        try:
            payload=json.loads(raw)
            if payload['format']!='aokb-demo-drafts-v1' or payload['publication_policy']!='drafts-only':
                raise ValueError('Unsupported demo format')
            rows=payload['records']
            if not isinstance(rows,list) or len(rows)>500:
                raise ValueError('Invalid record count')
            for row in rows:
                if row['model'] not in ALLOWED:
                    raise ValueError('Model not allowed in demo package')
                fields=row['fields']
                if 'content' in fields:
                    fields['content']=normalize_document(fields['content'])
                if row['model']=='pages.page' and (fields.get('created_by') is not None
                        or fields.get('is_published') or fields.get('published_content')):
                    raise ValueError('Pages must be drafts without an author')
                if row['model'] in ('pages.medicalcenter','pages.medicaldepartment') and (
                        fields.get('published_snapshot') or fields.get('published_at') or fields.get('published_revision')):
                    raise ValueError('Directory entries must be unpublished drafts')
        except (ValueError,TypeError,KeyError) as exc:
            raise CommandError('Invalid draft package: '+str(exc)) from exc
        fixture_path=None
        try:
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute('SELECT pg_advisory_xact_lock(426045021)')
                for model in (Page,Service,ServiceCategory,MedicalCenter,MedicalDepartment,MediaAsset,
                              PriceListRevision,PagePublication,ServicePublication):
                    if model.objects.exists():
                        raise CommandError('Content already exists. Nothing was imported or overwritten.')
                with tempfile.NamedTemporaryFile(mode='w',suffix='.json',encoding='utf-8',delete=False) as fixture:
                    json.dump(rows,fixture,ensure_ascii=False)
                    fixture_path=Path(fixture.name)
                call_command('loaddata',str(fixture_path),verbosity=0)
                # Import does not set a home page, create accounts or publish snapshots.
            self.stdout.write(self.style.SUCCESS('Demo drafts imported. Existing accounts preserved. Nothing published.'))
        finally:
            if fixture_path is not None:
                fixture_path.unlink(missing_ok=True)
