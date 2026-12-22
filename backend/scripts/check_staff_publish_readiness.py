"""Read-only validation of all current employee drafts."""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from pages.models import EmployeeRecord
from pages.employee_directory import VISIBLE, validate_fields, publication_summary

bad = []
for record in EmployeeRecord.objects.filter(VISIBLE).iterator(chunk_size=100):
    try:
        validate_fields(record.draft.get('fields', {}))
    except Exception as error:
        bad.append((record.pk, str(error)))
print('summary', publication_summary(), 'invalid', len(bad), bad[:10])
