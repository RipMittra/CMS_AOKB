"""Optional section fields, matching the browser sectionFields.js contract."""
import re

def validate_section_fields(kind, settings):
    if kind == 'section' and 'collapsible' in settings and type(settings['collapsible']) is not bool:
        raise ValueError('Invalid section disclosure setting')
    if kind == 'list' and 'searchable' in settings and type(settings['searchable']) is not bool:
        raise ValueError('Invalid list search setting')
    def string(row, key, limit):
        return key not in row or isinstance(row[key], str) and len(row[key]) <= limit
    if kind == 'documents':
        items = settings.get('items', [])
        if (not string(settings, 'title', 300) or not isinstance(items, list) or len(items) > 100
                or any(not isinstance(item, dict) or set(item) != {'title', 'url'}
                       or not string(item, 'title', 300) or not string(item, 'url', 2048) for item in items)):
            raise ValueError('Invalid documents block')
    if kind == 'serviceCatalog':
        if not string(settings,'catalogTitle',300) or settings.get('catalogSelection','all') not in ('all','selected'):
            raise ValueError('Invalid catalogue mode')
        for name in ('catalogCategories', 'catalogGroups'):
            ids = settings.get(name, [])
            if not isinstance(ids, list) or len(ids) > 300 or any(type(i) is not int or not 0 < i < 2**53 for i in ids):
                raise ValueError('Invalid service selection')
        if 'priceList' in settings and type(settings['priceList']) is not bool:
            raise ValueError('Invalid price list mode')
        if (not string(settings,'title',300) or settings.get('source','published_services') not in ('published_services','published_service_list')
                or any(key in settings and type(settings[key]) is not bool for key in ('searchable','showCategories','showHowTo'))):
            raise ValueError('Invalid service catalog settings')
    if kind == 'heading':
        if (not string(settings, 'text', 1000)
                or 'level' in settings and settings['level'] not in ('h1','h2','h3','h4','h5','h6')):
            raise ValueError('Invalid heading text or level')
    if kind == 'employees':
        if settings.get('displayMode', 'cards') not in ('cards', 'profile', 'directory', 'selected'):
            raise ValueError('Invalid employee display mode')
        items = settings.get('items', [])
        limits = {'id':100, 'name':300, 'position':500, 'department':500, 'experience':100,
                  'description':10000, 'imageUrl':2048, 'linkUrl':2048,
                  'biographyHtml':100000, 'sourceUrl':2048, 'phone':100, 'phoneLabel':200,
                  'education':30000, 'accreditation':30000, 'qualification':30000}
        if not isinstance(items, list) or len(items) > (2000 if settings.get('displayMode') == 'list' else 1000):
            raise ValueError('Invalid employees list')
        if settings.get('displayMode') == 'profile' and len(items) != 1:
            raise ValueError('A profile requires exactly one employee')
        for item in items:
            if not isinstance(item, dict) or any(not string(item,key,limit) for key,limit in limits.items()):
                raise ValueError('Invalid employee fields')
    if kind == 'infoTiles':
        if settings.get('displayMode', 'tiles') not in ('tiles', 'list'):
            raise ValueError('Invalid infoTiles display mode')
        if any(key in settings and type(settings[key]) is not bool for key in ('searchable','filterable')):
            raise ValueError('Invalid catalog flags')
        items = settings.get('items', [])
        if not isinstance(items, list) or len(items) > (2000 if settings.get('displayMode') == 'list' else 1000):
            raise ValueError('Invalid catalog items')
        for item in items:
            if not isinstance(item, dict) or not string(item,'category',200) or not string(item,'actionUrl',2048):
                raise ValueError('Invalid catalog item fields')
    if kind == 'contactDirectory':
        seen = set()
        for entry in settings.get('entries', []):
            if (not string(entry, 'linkText', 200) or not string(entry, 'linkUrl', 2048)
                    or 'showLink' in entry and type(entry['showLink']) is not bool):
                raise ValueError('Invalid contact extra link fields')
            if not string(entry, 'purpose', 500) or ('inFooter' in entry and type(entry['inFooter']) is not bool):
                raise ValueError('Invalid contact purpose or footer flag')
            if 'methods' in entry:
                methods = entry['methods']
                if not isinstance(methods, list) or len(methods) > 20:
                    raise ValueError('Invalid contact methods')
                for method in methods:
                    if (not isinstance(method, dict) or method.get('kind') not in ('phone', 'email')
                            or not isinstance(method.get('value'), str)
                            or len(method['value']) > (254 if method['kind'] == 'email' else 500)
                            or not isinstance(method.get('label'), str) or len(method['label']) > 200):
                        raise ValueError('Invalid contact method')
            if not string(entry,'group',200):
                raise ValueError('Invalid contact group')
            if 'id' in entry:
                ident = entry['id']
                if not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',ident) or ident in seen:
                    raise ValueError('Invalid or duplicate contact ID')
                seen.add(ident)
