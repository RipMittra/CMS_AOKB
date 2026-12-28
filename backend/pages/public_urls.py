"""Public navigation aliases shared with frontend/app/shared/publicUrls.js."""
from hashlib import sha256
import re

TABS = {
    "block-7962cda5-485c-4510-9294-b8f76595573f": "tab",
    "block-f06b7ee8-9307-408e-9a6f-a963305efca8": "place",
    "transfer-2c06340f3044f5c4099a": "tab",
    "v3-care": "care",
    "about-history-periods": "period",
    "v3-about": "tab",
    "v3-rights": "tab",
    "v3-history": "tab",
    "v3-structure": "tab",
    "v3-documents": "tab",
    "v3-patients": "tab",
    "v3-prevention": "tab",
    "v3-pregnancy": "tab",
    "topics-specialists": "tab",
    "sp-archive": "tab"
}
VALUES = {
    "block-1b41862f-0753-455b-8a14-d22c379df358": "units",
    "block-8f99dd7f-9438-4daf-8c99-5b2c8351d978": "directions",
    "block-2c6d68e2-a0fb-443f-b059-f5f606010dc6": "paid-services",
    "block-579d494d-dfdd-4f2f-bc11-13f6e8aac993": "requisites",
    "block-1341a5eb-bca9-42e4-b96a-a40a1bfcbff5": "hospital",
    "block-9cd8b61b-483a-4351-99bd-7f5feade99fb": "opc",
    "transfer-fba602725b3ca1c20c07": "services",
    "transfer-8c6bb00d993f06035b8a": "departments"
}


def digest(value):
    return sha256(value.encode('utf-8')).hexdigest()[:16]


def tab_key(block):
    return TABS.get(block) or 't-' + digest(block)


def public_id(value):
    return VALUES.get(value) or (value if re.fullmatch('[a-z0-9][a-z0-9-]{0,23}', value) else '~' + digest(value))
