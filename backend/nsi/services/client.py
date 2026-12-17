"""Optional federal adapter. Contract must be verified with an organization token."""
import json
import os
import time
import requests
from .parser import OID, MAX_UPLOAD, NsiError, validate_identity

ORIGIN = 'https://nsi.rosminzdrav.ru'


class NsiClient:
    def __init__(self):
        self.token = os.environ.get('NSI_API_TOKEN', '').strip()
        if not self.token:
            raise NsiError('Токен НСИ не настроен на сервере.')

    def _get(self, path, limit, params=None):
        for attempt in range(2):
            try:
                with requests.get(ORIGIN + path, params=params, timeout=(5, 15),
                                  allow_redirects=False, stream=True, verify=True) as response:
                    if response.status_code in (429, 502, 503, 504) and attempt == 0:
                        time.sleep(1)
                        continue
                    if response.status_code != 200:
                        raise NsiError(f'Федеральный сервис вернул HTTP {response.status_code}.')
                    content = bytearray()
                    deadline = time.monotonic() + 30
                    for block in response.iter_content(65536):
                        content.extend(block)
                        if len(content) > limit or time.monotonic() > deadline:
                            raise NsiError('Превышен лимит скачивания НСИ.')
                    return bytes(content)
            except requests.RequestException:
                if attempt:
                    raise NsiError('Не удалось подключиться к НСИ.') from None
                time.sleep(1)
        raise NsiError('Федеральный сервис недоступен.')

    def latest(self):
        raw = self._get('/port/rest/passport', 1024 * 1024,
                        {'userKey': self.token, 'identifier': OID, 'sort': 'version', 'direction': 'desc'})
        try:
            data = json.loads(raw)
            row = data[0] if isinstance(data, list) and data else data
            version = row['version']
            if not isinstance(version, str):
                raise ValueError()
            validate_identity(OID, version)
            if row.get('identifier') not in (None, OID):
                raise ValueError()
            return version
        except (ValueError, TypeError, KeyError, AttributeError):
            raise NsiError('Неизвестный формат паспорта НСИ.') from None

    def download(self, version):
        validate_identity(OID, version)
        name = f'{OID}_{version}_csv.zip'
        return self._get('/api/dataFiles/' + name, MAX_UPLOAD), name
