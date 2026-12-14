"""Pure Python parity fixture check. No Django installation or database required."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'backend'))
from pages.page_document import normalize_document

cases = json.loads((HERE / 'fixtures/documents-validation.json').read_text(encoding='utf-8'))
for case in cases:
    document = {'schemaVersion': 1, 'blocks': [{'id': 'docs', 'type': 'documents', 'settings': case['settings']}]}
    try:
        normalize_document(document)
        accepted = True
    except ValueError:
        accepted = False
    assert accepted == case['backend'], case['name']
print(f'{len(cases)} backend fixture cases passed; original server acceptance preserved')
