"""Conservative reorganization of the supplied contacts composition, never publication."""
import copy
import re
import uuid
from html.parser import HTMLParser
from .page_document import normalize_document


class Paragraphs(HTMLParser):
    def __init__(self, value):
        super().__init__(convert_charrefs=True)
        self.rows, self.current = [], []
        self.feed(value)

    def handle_data(self, data):
        self.current.append(data)

    def handle_endtag(self, tag):
        if tag == 'p':
            value = ''.join(self.current).strip()
            if value:
                self.rows.append(value)
            self.current = []


def reorganize_contacts(content):
    doc = normalize_document(content)
    nodes = {}
    def walk(rows):
        for row in rows:
            nodes[row['id']] = row
            walk(row.get('children', []))
    walk(doc['blocks'])
    def node(ident, kind):
        item = nodes.get(ident)
        if not item or item['type'] != kind:
            raise ValueError('Contacts structure changed; manual reconciliation is required.')
        return item
    tabs = node('block-7962cda5-485c-4510-9294-b8f76595573f', 'tabs')
    legal = node('block-579d494d-dfdd-4f2f-bc11-13f6e8aac993', 'section')
    travel = node('block-8f99dd7f-9438-4daf-8c99-5b2c8351d978', 'section')
    paid = node('block-2c6d68e2-a0fb-443f-b059-f5f606010dc6', 'section')
    units = node('block-1b41862f-0753-455b-8a14-d22c379df358', 'section')
    primary_text = node('block-0e436c56-e98b-4a79-8a7c-9fc935d1a213', 'text')
    paid_text = node('block-9508a79d-2af5-4bef-8614-d54dff181ce2', 'text')
    table = node('block-43cb9c8e-1b96-4aec-a8b1-13da05a46bca', 'table')
    if any(row['type'] == 'contactDirectory' for row in nodes.values()):
        raise ValueError('Structured contacts already exist; refusing duplicate or replacement.')
    if not all(row in tabs['children'] for row in (legal,travel,paid,units)):
        raise ValueError('Unexpected tabs composition.')
    namespace = uuid.UUID('49c760d2-fc77-4eb6-9a49-9dc94ba2f838')
    ident = lambda key: str(uuid.uuid5(namespace, key))
    def entry(key, name, **values):
        return {**dict(id=ident(key), name=name, address='', hours='', phone='', email='', inHeader=False), **values}
    def directory(block, title, entries, **extra):
        block.update(type='contactDirectory', name=title, data=dict(title=title, entries=entries, searchable=True, siteContacts=False, **extra), style={})
        block.pop('children', None)

    lines = Paragraphs(primary_text['data'].get('descriptionHtml','')).rows
    def value(prefix):
        matches = [line[len(prefix):].strip() for line in lines if line.startswith(prefix)]
        if len(matches) != 1:
            raise ValueError('Expected exactly one source contact field: '+prefix)
        return matches[0]
    primary = dict(id=ident('primary-directory'), type='contactDirectory', name='Основные контакты', data={}, style={}, responsive={})
    directory(primary, 'Основные контакты', [
        entry('call-center', 'Единый колл-центр', phone=value('Телефон CALL-ЦЕНТРА:')),
        entry('reception', 'Приёмная главного врача', phone=value('Приемная главного врача:')),
        entry('legal-email', 'Электронная почта для юридических лиц', email=value('E-mail:').split()[0]),
    ], address=value('Адрес:'))
    primary['data']['siteContacts'] = True
    primary['data']['entries'][0]['inHeader'] = True

    paid_rows = []
    original_paid = copy.deepcopy(paid_text)
    for index, line in enumerate(Paragraphs(paid_text['data'].get('descriptionHtml','')).rows):
        match = re.fullmatch(r'(.+?):\s*(\+?[\d ()–-]+)', line)
        if not match:
            raise ValueError('Unrecognized paid-services contact; refusing to drop text.')
        paid_rows.append(entry(f'paid-{index}', match[1], phone=match[2]))
    if not paid_rows:
        raise ValueError('Paid contacts are missing.')
    directory(paid_text, 'Контакты платных услуг', paid_rows)

    unit_rows = []
    original_table = copy.deepcopy(table)
    for row in table['data']['rows']:
        for cell in row:
            if not cell.strip():
                continue
            name, separator, body = cell.strip().partition('\n')
            if not separator or not body.startswith('Адрес:'):
                raise ValueError('Unrecognized subdivision contact; refusing to drop text.')
            for index, part in enumerate(re.split(r'(?=Адрес:)', body)):
                if not part.strip():
                    continue
                fields, active = {'address':[], 'hours':[], 'phone':[]}, None
                for line in part.splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    for prefix, field in [('Адрес:','address'),('График:','hours'),('Телефон:','phone')]:
                        if line.startswith(prefix):
                            active, line = field, line[len(prefix):].strip()
                            break
                    else:
                        if line.startswith('Будни'):
                            active = 'hours'
                    if active is None:
                        raise ValueError('Unrecognized contact field.')
                    fields[active].append(line)
                fields = {key:' '.join(value) for key,value in fields.items()}
                if not fields['address'] or not fields['phone']:
                    raise ValueError('Subdivision address or telephone is missing.')
                label = name + (f' — {fields["address"]}' if body.count('Адрес:') > 1 else '')
                unit_rows.append(entry('unit-'+str(len(unit_rows)), label, group='Обособленные подразделения', **fields))
    directory(table, 'Контакты подразделений', unit_rows)
    units['data']['title'] = 'Контакты подразделений'
    selected = [units, travel, paid, legal]
    tabs['children'] = selected + [row for row in tabs['children'] if row not in selected]
    doc['blocks'].insert(doc['blocks'].index(tabs), primary)
    for item in nodes.values():
        if item['type'] == 'text' and item['data'].get('descriptionHtml') and item['data'].get('description') == 'Введите текст для этого блока.':
            item['data']['description'] = ''
    return normalize_document(doc), {'primary_contacts':3, 'paid_contacts':len(paid_rows), 'subdivision_locations':len(unit_rows),
        'archived_table':original_table, 'archived_paid_text':original_paid,
        'note':'Values transferred from the supplied composition, not externally verified. Primary header choice requires review.'}
