"""Remove exactly one disposable QA database after checking its unique fixture."""
import os
import re
import sys
import uuid
from pathlib import Path
import psycopg
from psycopg import sql
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
from django.conf import settings

target, marker = sys.argv[1:]
marker = str(uuid.UUID(marker))
cfg = settings.DATABASES['default']
if not re.fullmatch(r'test_cms_browser_\d{8}_\d{6}', target) or target == cfg['NAME']:
    raise SystemExit('Refused: invalid QA database name')
connection = dict(user=cfg['USER'], password=cfg['PASSWORD'], host=cfg['HOST'], port=cfg['PORT'], connect_timeout=5)
with psycopg.connect(dbname=target, options='-c default_transaction_read_only=on', **connection) as qa:
    with qa.cursor() as cursor:
        cursor.execute('SELECT count(*) FROM pages_medicalcenter WHERE id=%s AND slug=%s', (marker, 'qa-center'))
        if cursor.fetchone()[0] != 1:
            raise SystemExit('Refused: QA marker does not match')
        cursor.execute("SELECT count(*) FROM auth_user WHERE username='cms-qa'")
        if cursor.fetchone()[0] != 1:
            raise SystemExit('Refused: QA account does not match')
with psycopg.connect(dbname=cfg['NAME'], autocommit=True, **connection) as admin:
    with admin.cursor() as cursor:
        cursor.execute(sql.SQL('DROP DATABASE {}').format(sql.Identifier(target)))
        cursor.execute('SELECT count(*) FROM pg_database WHERE datname=%s', (target,))
        if cursor.fetchone()[0] != 0:
            raise SystemExit('Cleanup not confirmed')
print('Removed verified disposable database:', target)
