"""Isolated published-contact helper checks; does not initialize Django or a DB."""
from copy import deepcopy
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'backend'))
sys.dont_write_bytecode = True
models = ModuleType('pages.models')
models.ContactDirectory = SimpleNamespace(objects=Mock())
models.PagePublication = SimpleNamespace(objects=Mock())
models.Page = SimpleNamespace(objects=Mock())
sys.modules['pages.models'] = models
from pages.contact_directory import contact_public_content, published_contact_block

def block(ident, entries, **data):
    return {'id': ident, 'type': 'contactDirectory', 'data': {'entries': entries, **data}}

published = block('main', [{'id': 'a', 'name': 'A'}, {'id': 'b', 'name': 'B'}, {'name': 'Legacy without ID'}], siteContacts=True)
query = models.ContactDirectory.objects.filter.return_value.values_list.return_value.first
query.return_value = published
assert published_contact_block() == published
models.PagePublication.objects.filter.assert_not_called()
models.Page.objects.filter.assert_not_called()
selected = block('selection', [{'id': 'stale'}], contactMode='selected', sourceBlockId='main', selectedContactIds=['b', 'missing', 'a'])
local = block('local', [{'id': 'local'}], contactMode='local', sourceBlockId='main')
main = block('main', [{'id': 'old'}], siteContacts=True, contactMode='selected')
content = {'schemaVersion': 2, 'blocks': [main, {'id': 'section', 'type': 'section', 'data': {}, 'children': [selected, local]}]}
original = deepcopy(content)
result = contact_public_content(SimpleNamespace(content=content))
assert result['blocks'][0]['data'] == published['data']
assert [row['id'] for row in result['blocks'][1]['children'][0]['data']['entries']] == ['b', 'a']
assert result['blocks'][1]['children'][1] == local
assert content == original
# The reorganized contact page deliberately no longer receives an inserted primary block.
without_main = {'schemaVersion': 2, 'blocks': content['blocks'][1:]}
resolved = contact_public_content(SimpleNamespace(content=without_main))
assert len(resolved['blocks']) == 1
assert [row['id'] for row in resolved['blocks'][0]['children'][0]['data']['entries']] == ['b', 'a']
query.return_value = None
models.PagePublication.objects.filter.return_value.first.return_value = SimpleNamespace(content={'blocks':[published]})
assert published_contact_block() == published
models.PagePublication.objects.filter.assert_called_once_with(path='/contacts/', is_active=True)
models.Page.objects.filter.assert_not_called()
models.PagePublication.objects.filter.return_value.first.return_value = None
assert published_contact_block() is None
assert contact_public_content(SimpleNamespace(content=without_main))['blocks'][0]['children'][0]['data']['entries'] == []
# A legacy published page source still resolves selected blocks before dedicated publication.
legacy = {'schemaVersion':2,'blocks':[published, without_main['blocks'][0]]}
assert [row['id'] for row in contact_public_content(SimpleNamespace(content=legacy))['blocks'][1]['children'][0]['data']['entries']] == ['b','a']
print('Public contact helper: published-only API source, fallback, recursive ordered selection, legacy IDs, no insertion, no stale copy or mutation passed')
