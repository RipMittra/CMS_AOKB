"""Collect the public specialists index into a local review file; no DB writes."""
import concurrent.futures
import html
import json
import re
from pathlib import Path
from urllib.parse import urljoin

import requests

BASE = 'https://www.aokb28.su'
OUT = Path(__file__).resolve().parents[1] / '.local' / 'staff_index_review.json'


def clean(value):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', value))).strip()


def page(number):
    url = f'{BASE}/specialists/?PAGEN_1={number}&SIZEN_1=20'
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            body = response.content.decode('utf-8', errors='replace')
            rows = []
            for block in re.findall(r'<div class="block-sotrudnik\b.*?</a>\s*</div>', body, re.S):
                href = re.search(r'<a href="([^"]+)"', block)
                name = re.search(r'<span class="name-sot">(.*?)</span>', block, re.S)
                position = re.search(r'<span class="job-title">(.*?)</span>', block, re.S)
                image = re.search(r'<img[^>]+src="([^"]+)"', block)
                department = re.search(r'<div class="mt-2 direction">(.*?)</div>', block, re.S)
                if href and name:
                    photo = urljoin(BASE, image.group(1)) if image and 'no_photo' not in image.group(1) else ''
                    rows.append({'name': clean(name.group(1)), 'position': clean(position.group(1)) if position else '',
                                 'department': clean(department.group(1)) if department else '', 'imageUrl': photo,
                                 'profileUrl': urljoin(BASE, href.group(1))})
            return number, rows
        except requests.RequestException:
            if attempt == 2:
                raise


if __name__ == '__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        results = sorted(pool.map(page, range(1, 68)))
    rows = [row for _, page_rows in results for row in page_rows]
    unique = {row['profileUrl']: row for row in rows}
    report = {'pages': {number: len(page_rows) for number, page_rows in results},
              'rows': list(unique.values()), 'total_rows': len(rows), 'unique_profiles': len(unique)}
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print('pages', len(results), 'total_rows', len(rows), 'unique_profiles', len(unique), 'empty_pages', [n for n, items in results if not items])
