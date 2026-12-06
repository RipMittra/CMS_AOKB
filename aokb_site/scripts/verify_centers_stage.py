"""One-off full verification against an isolated PostgreSQL test database."""
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
from django.conf import settings
settings.DATABASES['default']['TEST'] = {'NAME':'test_centers_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}
import django
django.setup()
from django.core.management import call_command
call_command('test','pages',interactive=False,verbosity=1)
