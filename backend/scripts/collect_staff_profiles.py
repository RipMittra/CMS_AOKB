"""Collect public profile details for review; does not change the CMS database."""
import concurrent.futures
import html
import json
import re
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1] / '.local'
INDEX = ROOT / 'staff_index_review.json'
OUT = ROOT / 'staff_profiles_review.json'
HEADINGS = {'education': 'Образование', 'accreditation': 'Периодическая аккредитация',
            'qualification': 'Квалификационная категория'}


def clean(value):
    value = re.sub(r'<br\s*/?>', ' ', value, flags=re.I)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', value))).strip()


def extract_field(body, heading):
    marker = re.search(re.escape(heading) + r'\s*:', body, re.I)
    if not marker:
        return ''
    remaining = body[marker.end():]
    next_heading = re.search(r'(?:Образование|Периодическая аккредитация|Квалификационная категория|Подразделение)\s*:', remaining, re.I)
    segment = remaining[:next_heading.start()] if next_heading else remaining[:5000]
    lists = re.findall(r'<li\b[^>]*>(.*?)</li>', segment, re.S | re.I)
    if lists:
        return '\n'.join(filter(None, (clean(item) for item in lists)))
    return clean(segment[:800])


def profile(row):
    for attempt in range(3):
        try:
            response = requests.get(row['profileUrl'], timeout=60)
            response.raise_for_status()
            body = response.content.decode('utf-8', errors='replace')
            details = re.search(r'<div class="detail_text"[^>]*>(.*?)</div>', body, re.S | re.I)
            detail = details.group(1) if details else ''
            fields = {key: extract_field(detail, heading) for key, heading in HEADINGS.items()}
            department = extract_field(detail, 'Подразделение')
            if department and not row['department']:
                row['department'] = department
            row.update(fields)
            row['detail_found'] = bool(details)
            row.pop('detail_error', None)
            return row
        except requests.RequestException:
            if attempt == 2:
                return {**row, 'detail_error': True}


if __name__ == '__main__':
    rows = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else json.loads(INDEX.read_text(encoding='utf-8'))['rows']
    pending = [row for row in rows if not row.get('detail_found')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        fetched = list(pool.map(profile, pending))
    updates = {row['profileUrl']: row for row in fetched}
    detailed = [updates.get(row['profileUrl'], row) for row in rows]
    OUT.write_text(json.dumps(detailed, ensure_ascii=False, indent=2), encoding='utf-8')
    print('profiles', len(detailed), 'detail_found', sum(row.get('detail_found', False) for row in detailed),
          'errors', sum(row.get('detail_error', False) for row in detailed),
          'education', sum(bool(row.get('education')) for row in detailed))
