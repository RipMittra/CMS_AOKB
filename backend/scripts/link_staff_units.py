"""Connect unit draft cards to employee records; keep manual fallback and publications."""
import argparse
import copy
import json
import os
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.db import transaction
from django.db.models import Q
from pages.models import EmployeeRecord, MedicalCenter, MedicalDepartment


def norm(value):
    return ' '.join((value or '').casefold().replace('ё', 'е').split())


def walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from walk(item)


def main(apply):
    employees = list(EmployeeRecord.objects.filter(Q(draft__deleted__isnull=True) | Q(draft__deleted=False)))
    by_name = defaultdict(list)
    by_department = defaultdict(list)
    for record in employees:
        fields = record.draft.get('fields', {})
        by_name[norm(fields.get('name'))].append(record)
        by_department[norm(fields.get('department'))].append(record)
    changes = []
    for unit in [*MedicalCenter.objects.all(), *MedicalDepartment.objects.all()]:
        content = copy.deepcopy(unit.content)
        blocks = [node for node in walk(content) if node.get('type') == 'employees' and node.get('data', {}).get('displayMode', 'cards') == 'cards']
        target = blocks[0] if blocks else None
        current = target.get('data', {}).get('items', []) if target else []
        matched = 0
        for item in current:
            candidates = by_name[norm(item.get('name'))]
            if len(candidates) == 1:
                record = candidates[0]
                if item.get('employeeId') != record.pk:
                    item['employeeId'] = record.pk
                    matched += 1
            if 'aokb28.su/specialists/' in item.get('linkUrl', ''):
                item['linkUrl'] = ''
        existing_names = {norm(item.get('name')) for item in current}
        candidates = by_department[norm(unit.title)]
        if isinstance(unit, MedicalCenter) and 'Перинатальный центр' in unit.title:
            candidates = [record for record in employees if 'перинатальн' in norm(record.draft['fields'].get('position')) and 'заведующ' in norm(record.draft['fields'].get('position'))]
        added = 0
        for record in candidates:
            fields = record.draft.get('fields', {})
            if norm(fields.get('name')) in existing_names:
                continue
            current.append({'id': f'unit-staff-{record.pk}', 'employeeId': record.pk,
                            'name': fields.get('name', ''), 'position': fields.get('position', ''),
                            'department': fields.get('department', ''), 'imageUrl': fields.get('imageUrl', ''), 'linkUrl': ''})
            existing_names.add(norm(fields.get('name')))
            added += 1
        if current and not target:
            content.setdefault('blocks', []).append({'id': 'unit-staff-directory', 'type': 'employees',
                'data': {'title': 'Сотрудники', 'displayMode': 'cards', 'items': current}, 'style': {}, 'responsive': {}})
        elif target:
            target['data']['items'] = current
        if content != unit.content:
            changes.append((unit, content, matched, added))
    print('units_changed', len(changes), 'linked_existing_cards', sum(row[2] for row in changes),
          'added_cards', sum(row[3] for row in changes))
    for unit, _, matched, added in changes:
        print(unit.title, 'linked', matched, 'added', added)
    if not apply:
        return
    backup = ROOT / '.local' / ('unit_staff_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '.json')
    backup.write_text(json.dumps([{'model': unit.__class__.__name__, 'id': str(unit.pk), 'content': unit.content,
                                   'draft_revision': unit.draft_revision} for unit, *_ in changes],
                                 ensure_ascii=False, indent=2), encoding='utf-8')
    with transaction.atomic():
        for unit, content, _, _ in changes:
            unit.content = content
            unit.draft_revision += 1
            unit.save(update_fields=['content', 'draft_revision', 'updated_at'])
    print('saved_unit_drafts', len(changes), 'backup', backup)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    main(parser.parse_args().apply)
