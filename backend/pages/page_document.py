"""Versioned persistence adapter; the editor can continue using legacy settings."""
import copy
import math
import re
from .block_validation import MAX_BLOCK_DEPTH, validate_content

STYLE_KEYS = set('width minWidth maxWidth height minHeight maxHeight padding paddingTop paddingRight paddingBottom paddingLeft marginTop marginRight marginBottom marginLeft fontSize textColor backgroundColor borderColor borderWidth borderStyle borderRadius shadow align layout columns gap'.split())


def check_style(style):
    if not isinstance(style, dict):
        raise ValueError('Invalid style')
    for key, value in style.items():
        if key not in STYLE_KEYS:
            raise ValueError('Unknown style property')
        number = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0
        if key in {'width', 'minWidth', 'maxWidth', 'height', 'minHeight', 'maxHeight'}:
            if not number and not (isinstance(value, str) and re.fullmatch(r'auto|[0-9]+(?:\.[0-9]+)?(?:px|%|rem|vh|vw)', value)):
                raise ValueError('Invalid dimension')
        elif key.endswith('Color'):
            if not isinstance(value, str) or not re.fullmatch(r'#(?:[a-fA-F0-9]{3,4}|[a-fA-F0-9]{6}|[a-fA-F0-9]{8})', value):
                raise ValueError('Invalid color')
        elif key == 'layout':
            if not isinstance(value, dict):
                raise ValueError('Invalid layout')
            for field, item in value.items():
                if field == 'mode' and item in ('grid', 'flex'):
                    continue
                if field not in ('columns', 'gap') or isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item) or item < 0:
                    raise ValueError('Invalid layout field')
                if field == 'columns' and (int(item) != item or not 1 <= item <= 4):
                    raise ValueError('Invalid column count')
        elif key in ('align', 'shadow', 'borderStyle'):
            options = {'align': ('left','center','right','justify'), 'shadow': ('none','soft','strong'), 'borderStyle': ('none','solid','dashed','dotted')}
            if value not in options[key]:
                raise ValueError('Invalid style option')
        elif not number:
            raise ValueError('Invalid numeric style')


def normalize_document(content):
    if not isinstance(content, dict) or not isinstance(content.get('blocks'), list):
        raise ValueError('Invalid document')
    version = content.get('schemaVersion', 1)
    if type(version) is not int or version not in (1, 2):
        raise ValueError('Unsupported document version')
    if version == 1:
        validate_content(content)

    def migrate(nodes, depth=0):
        if not isinstance(nodes, list) or depth > MAX_BLOCK_DEPTH and nodes:
            raise ValueError('Invalid nesting')
        result = []
        for node in nodes:
            if not isinstance(node, dict):
                raise ValueError('Invalid block')
            if version == 1:
                settings = node.get('settings', {})
                data = {k:v for k,v in settings.items() if k not in STYLE_KEYS and k != 'responsive'}
                style = {k:v for k,v in settings.items() if k in STYLE_KEYS}
                if style.get('layout') in ('grid', 'flex'):
                    style['layout'] = {'mode':style['layout']}
                responsive = settings.get('responsive', {})
            else:
                data, style, responsive = node.get('data'), node.get('style'), node.get('responsive', {})
            if not isinstance(data, dict) or any(key in STYLE_KEYS or key == 'responsive' for key in data):
                raise ValueError('Invalid block data')
            check_style(style)
            if not isinstance(responsive, dict):
                raise ValueError('Invalid responsive settings')
            for device, overrides in responsive.items():
                if device not in ('desktop','tablet','mobile'):
                    raise ValueError('Unknown device')
                check_style(overrides)
            block = {'id':node.get('id'), 'type':node.get('type'), 'name':node.get('name', node.get('type')), 'data':data, 'style':style, 'responsive':responsive}
            for flag in ('hidden','locked'):
                if flag in node:
                    if not isinstance(node[flag], bool):
                        raise ValueError('Invalid block flag')
                    block[flag] = node[flag]
            if 'children' in node:
                if not isinstance(node['children'], list):
                    raise ValueError('Invalid children')
                block['children'] = migrate(node['children'], depth + 1) if node['children'] else []
            result.append(block)
        return result

    blocks = migrate(content['blocks'])

    def legacy(nodes):
        return [dict(id=b['id'], type=b['type'], settings={**b['data'], **b['style']}, **({'children':legacy(b['children'])} if 'children' in b else {})) for b in nodes]

    validate_content({'blocks':legacy(blocks)})
    return copy.deepcopy({'schemaVersion':2, 'blocks':blocks})
