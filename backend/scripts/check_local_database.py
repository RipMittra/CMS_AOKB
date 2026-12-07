"""Read-only connection check; credentials come exclusively from the environment."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.conf import settings
import psycopg

cfg = settings.DATABASES['default']
try:
    with psycopg.connect(dbname=cfg['NAME'], user=cfg['USER'], password=cfg['PASSWORD'],
                         host=cfg['HOST'], port=cfg['PORT'], connect_timeout=5,
                         options='-c default_transaction_read_only=on -c statement_timeout=10000') as conn:
        with conn.cursor() as cursor:
            cursor.execute('SELECT current_database(), current_user, version()')
            name, user, version = cursor.fetchone()
            cursor.execute('SHOW transaction_read_only')
            readonly = cursor.fetchone()[0]
            cursor.execute("SELECT to_regclass('public.pages_page'), to_regclass('public.django_migrations')")
            pages, migrations = cursor.fetchone()
            result = dict(connected=True, database=name, user=user, server=version,
                          transaction_read_only=readonly, page_table_present=bool(pages))
            if migrations:
                cursor.execute("SELECT name FROM django_migrations WHERE app='pages' ORDER BY name")
                result['pages_migrations'] = [row[0] for row in cursor.fetchall()]
            if pages:
                cursor.execute('SELECT count(*) FROM pages_page')
                result['pages_count'] = cursor.fetchone()[0]
    print(json.dumps(result, ensure_ascii=True, indent=2))
except Exception as exc:
    # Driver exceptions may contain connection details; never print their message.
    message = str(exc).lower()
    category = next((name for name, terms in {
        'authentication_failed': ('password authentication failed', 'authentication failed', '28p01', 'парол', 'подлинности'),
        'database_not_found': ('does not exist', 'не существует'),
        'connection_refused': ('connection refused', 'actively refused', 'отверг'),
        'timeout': ('timeout', 'timed out'),
    }.items() if any(term in message for term in terms)), 'connection_failed')
    print(json.dumps({'connected': False, 'error_type': type(exc).__name__,
                      'category': category, 'sqlstate': getattr(exc, 'sqlstate', None)}))
    sys.exit(1)
