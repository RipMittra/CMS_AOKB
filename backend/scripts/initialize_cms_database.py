"""Explicit fresh initialization of Website_BD; no backup, per user instruction."""
import os
import sys
import json
from pathlib import Path
from datetime import datetime, timezone

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.conf import settings
from django.db import connection, transaction
from django.core.management import call_command
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.autodetector import MigrationAutodetector
from django.db.migrations.state import ProjectState
from django.apps import apps
from django.utils import translation
from psycopg import sql
from verify_cms_constraints import verify_constraints

if settings.DATABASES['default']['NAME'] != 'Website_BD':
    raise RuntimeError('Only Website_BD may be initialized by this script.')
report = {'database': 'Website_BD', 'timestamp_utc': datetime.now(timezone.utc).isoformat(),
          'backup': 'Not created, as explicitly requested by the user', 'success': False}
legacy = {'Blocks', 'Employees', 'Media_assets', 'News', 'Pages'}
try:
    # Legacy removal + complete migration + constraint checks commit together.
    with transaction.atomic():
        with connection.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(hashtext('website_bd_cms_initialization'))")
            cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")
            tables = {r[0] for r in cur.fetchall()}
            if tables != legacy:
                raise RuntimeError('Expected exactly the five audited legacy tables; refusing automatic reset.')
            for name in sorted(legacy):
                cur.execute(sql.SQL('LOCK TABLE public.{} IN ACCESS EXCLUSIVE MODE').format(sql.Identifier(name)))
            for name in sorted(legacy):
                cur.execute(sql.SQL('SELECT count(*) FROM public.{}').format(sql.Identifier(name)))
                if cur.fetchone()[0] != 0:
                    raise RuntimeError('A legacy table contains data; refusing reset.')
            report['removed_empty_tables'] = sorted(legacy)
            for name in sorted(legacy):
                cur.execute(sql.SQL('DROP TABLE public.{}').format(sql.Identifier(name)))
        print('Five empty legacy tables removed inside the initialization transaction.', flush=True)
        call_command('migrate', interactive=False, verbosity=1)
        print('Migrations complete; checking constraints.', flush=True)
        report['constraint_tests'] = verify_constraints()
        from pages.models import SiteConfiguration, Page, PagePublication
        SiteConfiguration.objects.get_or_create(pk=1)
        assert Page.objects.count() == 0
        assert PagePublication.objects.count() == 0
        loader = MigrationLoader(connection)
        assert not loader.graph.forwards_plan(('pages','0004_cms_page_schema')) or ('pages','0004_cms_page_schema') in loader.applied_migrations
        loader.check_consistent_history(connection)
        translation.activate('en')
        changes = MigrationAutodetector(loader.project_state(), ProjectState.from_apps(apps)).changes(graph=loader.graph)
        assert not changes, 'Models and migrations differ'
        report['applied_migrations'] = [list(k) for k in sorted(loader.applied_migrations)]
        with connection.cursor() as cur:
            cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
            report['tables'] = [r[0] for r in cur.fetchall()]
        report['pages_count'] = Page.objects.count()
        report['publications_count'] = PagePublication.objects.count()
    report['success'] = True
finally:
    out = backend.parent / 'отчёты' / 'WEBSITE_BD_INITIALIZATION_2026-11-20.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=True, indent=2))
