import copy
import json
import unittest
from pathlib import Path
from .page_document import normalize_document
from .block_validation import validate_content, MAX_BLOCK_DEPTH


class NavigationCatalogTests(unittest.TestCase):
    def document(self):
        fixtures = json.loads((Path(__file__).parent / 'fixtures' / 'section-presets.json').read_text(encoding='utf-8'))
        return next(row['document'] for row in fixtures if row['id'] == 'centers')

    def test_browser_preset_roundtrip_and_stable_ids(self):
        document = self.document()
        before = copy.deepcopy(document)
        self.assertEqual(normalize_document(document), before)
        self.assertEqual(document, before)

    def test_records_require_correct_parent_and_source(self):
        for mutation in ('parent', 'source', 'flag'):
            document = self.document()
            catalog = document['blocks'][1]
            if mutation == 'parent':
                document['blocks'] = catalog['children']
            elif mutation == 'source':
                catalog['data']['source'] = 'unknown'
            else:
                catalog['data']['searchable'] = 'yes'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                normalize_document(document)

    def test_depth_boundary(self):
        node = {'id': 'leaf', 'type': 'text'}
        for index in range(MAX_BLOCK_DEPTH):
            node = {'id': str(index), 'type': 'section', 'children': [node]}
        validate_content({'blocks': [node]})
        with self.assertRaises(ValueError):
            validate_content({'blocks': [{'id': 'overflow', 'type': 'section', 'children': [node]}]})
