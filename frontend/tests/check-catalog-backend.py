"""Compare catalog v1/v2 validation with the unchanged pre-migration backend.
No database or Django server is used. --capture only for a baseline checkout.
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
baseline = json.loads((HERE / 'fixtures/catalog-contract-baseline.json').read_text(encoding='utf-8'))
expected_path = HERE / 'fixtures/catalog-backend-baseline.json'
results = {}

def check(key, content):
    try:
        normalized = normalize_document(content)
    except (ValueError, TypeError) as error:
        results[key] = {'error': type(error).__name__, 'message': str(error)}
    else:
        results[key] = {'sha256': hashlib.sha256(json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}

def wrap(kind, row):
    if kind == 'catalog': return [row]
    entry = row if kind == 'catalogEntry' else {'id':'entry', 'type':'catalogEntry', 'settings':{}, 'children':[row]}
    return [{'id':'root','type':'catalog','settings':{},'children':[entry]}]

for f in baseline['blocks']:
    kind = f['type']
    check(f'{kind}:insert-v1', {'schemaVersion':1,'blocks':wrap(kind,f['layout'])})
    check(f'{kind}:insert-v2', f['doc'])
    for i, row in enumerate(f['cases']):
        block = {'id':kind,'type':kind,'children':[]}
        if 'settings' in row: block['settings'] = row['settings']
        check(f'{kind}:settings:{i}', {'schemaVersion':1,'blocks':wrap(kind,block)})
        if 'doc' in row: check(f'{kind}:v2:{i}', row['doc'])
    for child in baseline['allowedTypes']:
        settings = {'entries':[]} if child == 'contactDirectory' else {'title':'','address':'','mapUrl':'','routeUrl':''} if child == 'contactMap' else {'rows':[['']], 'header':True} if child == 'table' else {}
        check(f'{kind}:child:{child}', {'schemaVersion':1,'blocks':wrap(kind,{'id':kind,'type':kind,'settings':{},'children':[{'id':'child','type':child,'settings':settings}]})})
    check(f'{kind}:root', {'schemaVersion':1,'blocks':[f['layout']]})
if args.capture:
    expected_path.write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
else:
    expected = json.loads(expected_path.read_text(encoding='utf-8'))
    assert results == expected, [key for key, result in results.items() if expected.get(key) != result]
print(f'{len(results)} Python normalization/validation cases: {sum("sha256" in r for r in results.values())} accepted, {sum("error" in r for r in results.values())} rejected')
