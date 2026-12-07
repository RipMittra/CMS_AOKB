"""Inspect the configured database without DDL, migrations, or application writes."""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.conf import settings
from django.apps import apps
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.state import ProjectState
from django.db.migrations.autodetector import MigrationAutodetector
from django.utils import translation
import psycopg
from psycopg import sql

translation.activate('en')
loader = MigrationLoader(None)
model_changes = MigrationAutodetector(loader.project_state(), ProjectState.from_apps(apps)).changes(graph=loader.graph)
cfg = settings.DATABASES['default']
report = {'audited_at_utc': datetime.now(timezone.utc).isoformat(),
          'runtime': {'django': django.get_version(), 'python': sys.version.split()[0], 'psycopg': psycopg.__version__},
          'model_changes_without_migrations': {a: [m.name for m in ms] for a, ms in model_changes.items()}}
with psycopg.connect(dbname=cfg['NAME'], user=cfg['USER'], password=cfg['PASSWORD'],
                     host=cfg['HOST'], port=cfg['PORT'], connect_timeout=5,
                     options='-c default_transaction_read_only=on -c statement_timeout=15000') as conn:
    with conn.cursor() as cur:
        def rows(query, params=None):
            cur.execute(query, params)
            return [dict(zip([d.name for d in cur.description], r)) for r in cur.fetchall()]
        report['database'] = rows('''SELECT current_database() AS name, current_user AS username,
            version() AS version, current_schema() AS current_schema,
            current_setting('search_path') AS search_path,
            current_setting('transaction_read_only') AS transaction_read_only,
            current_setting('server_encoding') AS encoding''')[0]
        report['database_privileges'] = rows('''SELECT pg_get_userbyid(datdba) AS owner,
            has_database_privilege(current_user, oid, 'CONNECT') AS can_connect,
            has_database_privilege(current_user, oid, 'CREATE') AS can_create_schema,
            pg_database_size(oid) AS size_bytes
            FROM pg_database WHERE datname=current_database()''')[0]
        report['verification_databases'] = rows("SELECT datname AS name FROM pg_database WHERE datname LIKE 'test_centers_%' OR datname LIKE 'test_cms_browser_%' ORDER BY datname")
        report['role_flags'] = rows('SELECT rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname=current_user')[0]
        report['schemas'] = rows('''SELECT nspname AS name, pg_get_userbyid(nspowner) AS owner,
            has_schema_privilege(current_user,oid,'USAGE') AS can_use,
            has_schema_privilege(current_user,oid,'CREATE') AS can_create
            FROM pg_namespace WHERE nspname NOT LIKE 'pg_%' AND nspname <> 'information_schema' ORDER BY nspname''')
        report['relations'] = rows('''SELECT n.nspname AS schema,c.relname AS name,c.relkind AS kind,
            pg_get_userbyid(c.relowner) AS owner FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname NOT LIKE 'pg_%' AND n.nspname <> 'information_schema'
            ORDER BY n.nspname,c.relname''')
        report['extensions'] = rows('SELECT extname AS name,extversion AS version FROM pg_extension ORDER BY extname')
        report['routines'] = rows('''SELECT n.nspname AS schema,p.proname AS name FROM pg_proc p
            JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname NOT LIKE 'pg_%'
            AND n.nspname <> 'information_schema' ORDER BY n.nspname,p.proname''')
        report['columns'] = rows('''SELECT table_schema,table_name,column_name,data_type,udt_name,character_maximum_length,is_nullable
            FROM information_schema.columns WHERE table_schema NOT LIKE 'pg_%'
            AND table_schema <> 'information_schema' ORDER BY table_schema,table_name,ordinal_position''')
        report['constraints'] = rows('''SELECT n.nspname AS schema,c.relname AS table_name,
            co.conname AS name,pg_get_constraintdef(co.oid) AS definition
            FROM pg_constraint co JOIN pg_class c ON c.oid=co.conrelid
            JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname NOT LIKE 'pg_%'
            AND n.nspname <> 'information_schema' ORDER BY n.nspname,c.relname,co.conname''')
        relations = {(r['schema'],r['name']) for r in report['relations'] if r['kind'] in ('r','p')}
        report['row_counts'] = []
        for schema, name in sorted(relations):
            cur.execute(sql.SQL('SELECT count(*) FROM {}.{}').format(sql.Identifier(schema),sql.Identifier(name)))
            report['row_counts'].append({'schema':schema,'table':name,'count':cur.fetchone()[0]})
        schema = report['database']['current_schema']
        applied = []
        if (schema,'django_migrations') in relations:
            applied = rows(sql.SQL('SELECT app,name FROM {}.django_migrations ORDER BY app,name').format(sql.Identifier(schema)))
        report['applied_migrations'] = applied
        applied_set = {(r['app'],r['name']) for r in applied}
        report['pending_migrations'] = [{'app':a,'name':n} for a,n in sorted(loader.disk_migrations) if (a,n) not in applied_set]
        report['unknown_applied_migrations'] = [r for r in applied if (r['app'],r['name']) not in loader.disk_migrations]
        report['migration_dependency_issues'] = [
            {'app':a,'name':n,'missing_dependency':list(parent.key)}
            for a,n in applied_set if (a,n) in loader.graph.node_map
            for parent in loader.graph.node_map[(a,n)].parents if parent.key not in applied_set]
        expected = sorted({m._meta.db_table for m in apps.get_models() if m._meta.managed and not m._meta.proxy}
                          | {f.remote_field.through._meta.db_table for m in apps.get_models() for f in m._meta.local_many_to_many if f.remote_field.through._meta.auto_created})
        report['expected_tables'] = expected
        report['existing_expected_tables'] = sorted(name for s,name in relations if s==schema and name in expected)
        report['project_page_tables_any_schema'] = [r for r in report['relations'] if r['name'] in ('pages_page','pages_pagepublication','pages_mediaasset')]

out = backend.parent / 'отчёты' / f"WEBSITE_BD_AUDIT_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"
out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:report[k] for k in ('database','schemas','row_counts','existing_expected_tables','model_changes_without_migrations')},ensure_ascii=True,indent=2))
print('Pending migrations:', len(report['pending_migrations']))
print('Full audit saved to:', out.name)
