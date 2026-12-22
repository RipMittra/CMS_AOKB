"""Import reviewed public staff data as CMS drafts. Never publish records."""
import argparse
import copy
import json
import os
import sys
import uuid
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.db import transaction
from pages.models import EmployeeRecord
from collect_staff_profiles import OUT, extract_field, HEADINGS, clean


def key(fields):
    return (fields.get('name', '').strip().casefold(), fields.get('position', '').strip().casefold())


def split_legacy(fields):
    bio = fields.get('biographyHtml', '')
    if not bio or not any(label in bio for label in HEADINGS.values()):
        return fields
    updated = copy.deepcopy(fields)
    for field, heading in HEADINGS.items():
        if not updated.get(field):
            updated[field] = extract_field(bio, heading)
    # Existing seven profiles contain only the labelled lists in this field.
    # Retain any unrecognized material rather than silently discarding it.
    remainder = clean(bio)
    for heading in ('Подразделение', *HEADINGS.values()):
        remainder = remainder.replace(heading + ':', '')
    for field in HEADINGS:
        remainder = remainder.replace(updated.get(field, ''), '')
    if not remainder.strip(' :;,.\n'):
        updated['biographyHtml'] = ''
    return updated


def main(apply):
    source = json.loads(OUT.read_text(encoding='utf-8'))
    if len(source) != 1331 or len({row['profileUrl'] for row in source}) != 1331:
        raise RuntimeError('Source inventory is incomplete or contains duplicate profile URLs.')
    if any(not row.get('detail_found') or not row.get('name') or not row.get('position') for row in source):
        raise RuntimeError('Some source profiles are incomplete.')
    existing = list(EmployeeRecord.objects.all().order_by('id'))
    by_key = {}
    for record in existing:
        by_key.setdefault(key(record.draft.get('fields', {})), []).append(record)
    source_counts = Counter(key(row) for row in source)
    updates, creates, ambiguous = [], [], []
    used = set()
    for row in source:
        matches = [record for record in by_key.get(key(row), []) if record.pk not in used]
        if len(matches) == 1 and source_counts[key(row)] == 1:
            record = matches[0]
            used.add(record.pk)
            fields = split_legacy(record.draft.get('fields', {}))
            if record.pk in {21, 22, 23, 24, 25, 26, 27}:
                fields['biographyHtml'] = ''
            fields.pop('sourceUrl', None)
            for name in ('department', 'imageUrl', *HEADINGS):
                if not fields.get(name) and row.get(name):
                    fields[name] = row[name]
            updates.append((record, fields))
        elif matches:
            ambiguous.append(row['name'])
        else:
            creates.append(row)
    print('source', len(source), 'existing', len(existing), 'updates', len(updates),
          'creates', len(creates), 'ambiguous', len(ambiguous), 'unmatched_existing', len(existing)-len(used))
    if ambiguous:
        raise RuntimeError('Ambiguous existing records: ' + ', '.join(ambiguous[:10]))
    if not apply:
        return
    backup_dir = ROOT / '.local' / ('staff_import_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
    backup_dir.mkdir(parents=True, exist_ok=False)
    (backup_dir / 'existing_records.json').write_text(json.dumps([
        {'id': record.pk, 'draft': record.draft, 'published': record.published,
         'draft_revision': record.draft_revision, 'source_revision': record.source_revision,
         'publication_version': record.publication_version, 'is_active': record.is_active}
        for record in existing], ensure_ascii=False, indent=2), encoding='utf-8')
    with transaction.atomic():
        for record, fields in updates:
            if record.draft.get('fields', {}) != fields:
                record.draft = {**record.draft, 'fields': fields}
                record.draft_revision += 1
                record.save(update_fields=['draft', 'draft_revision'])
        for row in creates:
            fields = {name: row.get(name, '') for name in
                      ('name', 'position', 'department', 'imageUrl', 'education', 'accreditation', 'qualification')}
            fields.update({'description': '', 'experience': '', 'biographyHtml': ''})
            EmployeeRecord.objects.create(client_id=uuid.uuid4(), draft={'fields': fields, 'extraBlocks': []})
    print('saved_drafts', EmployeeRecord.objects.count(), 'backup', backup_dir)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    main(parser.parse_args().apply)
