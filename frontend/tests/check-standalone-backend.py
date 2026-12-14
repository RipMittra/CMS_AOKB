"""Compare against the pre-migration Python document validator (no Django/DB)."""
import json
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'backend'))
from pages.page_document import normalize_document
entries = json.loads((HERE / 'fixtures/standalone-contract-baseline.json').read_text(encoding='utf-8'))['blocks']
count = 0
for entry in entries:
    for index, row in enumerate(entry['cases']):
        kind = entry['type']
        try:
            normalize_document({'schemaVersion': 1, 'blocks': [{'id': kind, 'type': kind, 'settings': row['settings']}]})
            accepted = True
        except (ValueError, TypeError):
            accepted = False
        assert accepted == row['backend'], (kind, index)
        count += 1
print(f'{count} backend fixture cases passed; historical acceptance preserved')
