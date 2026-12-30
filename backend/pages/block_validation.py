"""Structural validation for the version-1 builder document, independent of DRF."""
from .section_fields import validate_section_fields
ALLOWED_TYPES = frozenset('heading text image list button divider container infoTiles hero demoBanner services news departments contacts slider employees organizations infpanel statistic awards'.split())
CHILD_TYPES = frozenset('heading text image list button divider container'.split())
MAX_BLOCK_DEPTH = 5
# A revision must round-trip losslessly through a JavaScript JSON client.
MAX_SAFE_REVISION = 2 ** 53 - 1

LAYOUT_TYPES = frozenset('catalog catalogEntry catalogDetail container section columns2 columns3 textImage cardGroup card tabs'.split())
BASIC_TYPES = frozenset('heading text image list button divider table documents'.split())
CONTACT_TYPES = frozenset({'contactDirectory', 'contactMap'})
ALLOWED_TYPES = ALLOWED_TYPES | LAYOUT_TYPES | BASIC_TYPES | CONTACT_TYPES | {'serviceCatalog'}
CATALOG_CONTENT_TYPES = BASIC_TYPES | CONTACT_TYPES | {'employees'} | {'section', 'columns2', 'columns3', 'textImage', 'tabs'}


def valid_directory_revision(value):
    return type(value) is int and 1 <= value <= MAX_SAFE_REVISION


def allowed_children(parent):
    if parent == 'catalog':
        return {'catalogEntry'}
    if parent == 'catalogEntry':
        return BASIC_TYPES | CONTACT_TYPES | {'employees'} | {'section', 'catalogDetail'}
    if parent == 'catalogDetail':
        return BASIC_TYPES | CONTACT_TYPES | {'employees'} | {'section', 'textImage'}
    if parent == 'tabs':
        return {'section'}
    if parent == 'section':
        return BASIC_TYPES | {'infoTiles', 'serviceCatalog'} | CONTACT_TYPES | {'employees'} | (LAYOUT_TYPES - {'card', 'catalogEntry', 'catalogDetail'})
    if parent == 'cardGroup':
        return {'card'}
    if parent == 'card':
        return {'image', 'heading', 'text', 'button'}
    if parent == 'textImage':
        return {'text', 'image'}
    if parent in {'columns2', 'columns3'}:
        return BASIC_TYPES
    return BASIC_TYPES | CONTACT_TYPES | {'employees'} | (LAYOUT_TYPES - {'card', 'tabs', 'catalogEntry', 'catalogDetail'}) if parent in LAYOUT_TYPES else set()


def validate_content(content):
    if not isinstance(content, dict) or not isinstance(content.get('blocks'), list):
        raise ValueError('content.blocks: expected array')
    seen = set()
    count = 0
    service_catalogs = 0

    def walk(nodes, depth, parent=None, catalog_scope=False):
        nonlocal count, service_catalogs
        if depth > MAX_BLOCK_DEPTH:
            raise ValueError('Maximum nesting depth is 5')
        for node in nodes:
            count += 1
            if count > 1000:
                raise ValueError('Maximum number of blocks is 1000')
            if not isinstance(node, dict):
                raise ValueError('Invalid block')
            block_id = node.get('id')
            if not isinstance(block_id, str) or not block_id or block_id in seen:
                raise ValueError('Invalid or duplicate block ID')
            seen.add(block_id)
            block_type = node.get('type')
            if not isinstance(block_type, str) or block_type not in ALLOWED_TYPES:
                raise ValueError('Unknown block type')
            if block_type == 'serviceCatalog' and node.get('settings',{}).get('source') != 'published_service_list' and node.get('settings',{}).get('priceList') is not True:
                service_catalogs += 1
                if parent is not None or service_catalogs > 1:
                    raise ValueError('Only one service catalog at page root is allowed')
            if catalog_scope and block_type not in CATALOG_CONTENT_TYPES | {'catalogEntry', 'catalogDetail'}:
                raise ValueError('Type not allowed inside catalog')
            if not parent and block_type in {'catalogEntry', 'catalogDetail'}:
                raise ValueError('Catalog record requires a parent')
            if parent and block_type not in allowed_children(parent):
                raise ValueError('Type not allowed inside container')
            if 'settings' in node and not isinstance(node['settings'], dict):
                raise ValueError('Invalid settings')
            settings = node.get('settings', {})
            if block_type in {'catalog', 'catalogEntry', 'catalogDetail'}:
                for key in ('title', 'descriptionLabel', 'collectionLabel'):
                    if key in settings and (not isinstance(settings[key], str) or len(settings[key]) > 300):
                        raise ValueError('Invalid catalog text')
                if block_type in {'catalogEntry','catalogDetail'}:
                    import uuid
                    if 'directoryId' in settings or 'directoryRevision' in settings:
                        try:
                            if not isinstance(settings.get('directoryId'),str):
                                raise ValueError()
                            parsed = str(uuid.UUID(settings['directoryId']))
                            if parsed != settings['directoryId'].lower():
                                raise ValueError()
                            if not valid_directory_revision(settings.get('directoryRevision')):
                                raise ValueError()
                        except (ValueError,AttributeError):
                            raise ValueError('Invalid directory reference')
                    if 'hideUnitSummary' in settings and not isinstance(settings['hideUnitSummary'], bool):
                        raise ValueError('Invalid summary visibility')
                    for key,limit in [('unitSummary',1000),('unitHours',500),('pageHours',500)]:
                        if key in settings and (not isinstance(settings[key],str) or len(settings[key])>limit):
                            raise ValueError('Invalid unit information')
                    if 'directoryPublishedRevision' in settings and (not settings.get('directoryId') or not valid_directory_revision(settings['directoryPublishedRevision'])):
                        raise ValueError('Invalid published directory reference')
                if ('source' in settings and settings['source'] != 'inline'
                        or 'formatVersion' in settings and (type(settings['formatVersion']) is not int or settings['formatVersion'] != 1)
                        or 'searchable' in settings and type(settings['searchable']) is not bool):
                    raise ValueError('Invalid catalog settings')
            if block_type == 'contactDirectory':
                if settings.get('contactLayout', 'auto') not in ('auto', 'tiles', 'list'):
                    raise ValueError('Invalid contact layout')
                if settings.get('contactMode', 'local') not in ('local', 'selected'):
                    raise ValueError('Invalid contact source')
                selected = settings.get('selectedContactIds', [])
                if (not isinstance(selected, list) or len(selected) > 100 or
                        any(not isinstance(key, str) or not key or len(key) > 200 for key in selected) or
                        len(set(selected)) != len(selected)):
                    raise ValueError('Invalid selected contacts')
                if 'sourceBlockId' in settings and (
                        not isinstance(settings['sourceBlockId'], str) or not settings['sourceBlockId'] or
                        len(settings['sourceBlockId']) > 200):
                    raise ValueError('Invalid contact source block')
                entries = settings.get('entries')
                if not isinstance(entries, list) or len(entries) > 100:
                    raise ValueError('Invalid contact directory')
                for entry in entries:
                    if (not isinstance(entry, dict)
                            or any(not isinstance(entry.get(key), str) or len(entry[key]) > 500
                                   for key in ('name', 'address', 'hours', 'phone'))
                            or ('inHeader' in entry and not isinstance(entry['inHeader'], bool))):
                        raise ValueError('Invalid contact directory entry')
                if 'siteContacts' in settings and not isinstance(settings['siteContacts'], bool):
                    raise ValueError('Invalid site contacts flag')
                if 'searchable' in settings and not isinstance(settings['searchable'], bool):
                    raise ValueError('Invalid contact search flag')
                for entry in entries:
                    if 'email' in entry and (not isinstance(entry['email'],str) or len(entry['email'])>254):
                        raise ValueError('Invalid contact email')
            if block_type == 'contactMap' and any(
                not isinstance(settings.get(key), str) or len(settings[key]) > 2048
                for key in ('title', 'address', 'mapUrl', 'routeUrl')
            ):
                raise ValueError('Invalid contact map settings')
            if block_type == 'contactMap' and any(
                key in settings and (not isinstance(settings[key], str) or len(settings[key]) > 2048)
                for key in ('buttonText', 'corpusLabel', 'corpusAddress', 'hospitalLabel', 'hospitalAddress')
            ):
                raise ValueError('Invalid contact map labels')
            if block_type == 'table':
                rows = node.get('settings', {}).get('rows')
                if (not isinstance(rows, list) or not 1 <= len(rows) <= 50
                        or not isinstance(rows[0], list) or not 1 <= len(rows[0]) <= 12
                        or any(not isinstance(row, list) or len(row) != len(rows[0])
                               or any(not isinstance(cell, str) or len(cell) > 10000 for cell in row) for row in rows)):
                    raise ValueError('Invalid table')
            validate_section_fields(block_type,settings)
            if 'children' in node:
                children = node['children']
                if not isinstance(children, list):
                    raise ValueError('Invalid children')
                if children and block_type not in LAYOUT_TYPES:
                    raise ValueError('Only container accepts children')
                if children:
                    walk(children, depth + 1, block_type, catalog_scope or block_type == 'catalog')

    walk(content['blocks'], 0)
    return content


