"""Back up local data, transfer employees, configure the existing universal page draft."""
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.db import transaction
from pages.models import Page, PagePublication, EmployeeRecord
from pages.cms_service import write_draft

cfg = settings.DATABASES['default']
if cfg['NAME'] != 'Website_BD' or cfg['HOST'] not in ('127.0.0.1', 'localhost'):
    raise RuntimeError('Only local Website_BD is supported')
out = backend.parent / 'storage' / 'backups' / ('employee_directory_' + datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S'))
out.mkdir(parents=True)
before = list(Page.objects.order_by('pk').values())
publications = list(PagePublication.objects.order_by('pk').values())
for name, data in [('pages.json', before), ('publications.json', publications)]:
    (out / name).write_text(json.dumps(data, ensure_ascii=False, default=str), encoding='utf-8')
call_command('migrate', 'pages', verbosity=1)
with transaction.atomic():
    users = list(get_user_model().objects.filter(is_active=True, groups__name='Administrator').distinct())
    if len(users) != 1:
        raise RuntimeError('One CMS administrator required')
    page = Page.objects.get(slug='employee', parent=None)
    content = {'schemaVersion': 2, 'blocks': [
        {'id': 'employee-universal-profile', 'type': 'employees',
         'data': {'displayMode': 'selected', 'items': []}, 'style': {}, 'responsive': {}},
    ]}
    if page.content != content:
        write_draft(users[0], {'operation_id': str(uuid.uuid4()), 'expected_revision': page.draft_revision,
                             'changes': {'content': content}}, pk=page.pk)
    if list(PagePublication.objects.order_by('pk').values()) != publications:
        raise RuntimeError('Page publications changed; rollback')
    untouched = [row for row in before if row['id'] != page.pk]
    if list(Page.objects.filter(pk__in=[row['id'] for row in untouched]).order_by('pk').values()) != untouched:
        raise RuntimeError('Unrelated pages changed; rollback')
    report = {'employees': list(EmployeeRecord.objects.values('id', 'source_page_id', 'is_active', 'draft_revision')),
              'universal_page': '/employee/?id=<employee-id>', 'page_publications_unchanged': True,
              'original_profile_pages_retained_as_archive': True, 'backup': str(out)}
    (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False))
