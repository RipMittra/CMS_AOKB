"""Compare v1/v2 and nesting outcomes to the pre-migration Python validator.
Run without Django/database. --capture is only for generating fixtures from a baseline checkout.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--backend', type=Path, default=HERE.parent.parent / 'backend')
parser.add_argument('--capture', action='store_true')
args = parser.parse_args()
sys.path.insert(0, str(args.backend.resolve()))
from pages.page_document import normalize_document

baseline = json.loads((HERE / 'fixtures/layout-contract-baseline.json').read_text(encoding='utf-8'))
expected_path = HERE / 'fixtures/composite-backend-baseline.json'
results = {}

def check(key, content):
    try:
        normalized = normalize_document(content)
    except (ValueError, TypeError) as error:
        results[key] = {'error': type(error).__name__, 'message': str(error)}
    else:
        results[key] = {'sha256': hashlib.sha256(json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}

for entry in baseline['blocks']:
    kind = entry['type']
    check(f'{kind}:insert-v1', {'schemaVersion': 1, 'blocks': [entry['block']]})
    check(f'{kind}:insert-v2', entry['document'])
    for i, row in enumerate(entry['cases']):
        check(f'{kind}:settings:{i}', {'schemaVersion': 1, 'blocks': [{'id': kind, 'type': kind, 'settings': row['settings'], 'children': []}]})
    for child in baseline['allowedTypes']:
        settings = {'entries': []} if child == 'contactDirectory' else {'title':'','address':'','mapUrl':'','routeUrl':''} if child == 'contactMap' else {'rows': [['']], 'header': True} if child == 'table' else {}
        check(f'{kind}:child:{child}', {'schemaVersion': 1, 'blocks': [{'id': 'parent', 'type': kind, 'settings': {}, 'children': [{'id': 'child', 'type': child, 'settings': settings}]}]})
if args.capture:
    expected_path.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
else:
    expected = json.loads(expected_path.read_text(encoding='utf-8'))
    assert results == expected, [key for key, result in results.items() if expected.get(key) != result]
print(f'{len(results)} Python normalization/validation cases: {sum("sha256" in r for r in results.values())} accepted, {sum("error" in r for r in results.values())} rejected')
