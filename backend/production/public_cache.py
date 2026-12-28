"""Cache only rendered public JSON. Never deserialize executable objects."""
from hashlib import sha256
import logging
import os
from pathlib import Path
import secrets

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from django.urls import resolve
from redis.exceptions import RedisError

from .stores import pages

log = logging.getLogger('django.aokb.cache')
# Same local volume for Gunicorn and the price worker. Independent of Redis
# recovery: a publication during an outage still retires all previous keys.
VERSION = Path('/var/lib/aokb-epoch/current')
TTL = {
    '/api/public/pages/resolve/': 600,
    '/api/public/navigation/': 1800,
    '/api/public/news/': 300,
    '/api/public/services/': 600,
    '/api/public/employees/': 900,
    '/api/public/contact-directory/': 1800,
}


def invalidate():
    token = secrets.token_hex(16)
    tmp = VERSION.with_name(token)
    try:
        tmp.write_text(token, encoding='ascii')
        os.replace(tmp, VERSION)
    except OSError:
        log.exception('Could not rotate public cache generation')
        try:
            VERSION.unlink(missing_ok=True)
        except OSError:
            log.exception('Disable PUBLIC_CACHE until shared storage is restored')


def cache_key(request):
    if (not settings.PUBLIC_CACHE or request.method != 'GET' or request.path_info not in TTL
            or request.COOKIES or request.headers.get('Authorization')
            or request.headers.get('Range') or request.headers.get('Origin')
            or request.headers.get('Accept', '*/*') not in ('*/*', 'application/json')
            or len(request.META.get('QUERY_STRING', '')) > 2048):
        return None
    # Fail closed if a route ever starts using session or token authentication.
    view = getattr(resolve(request.path_info).func, 'cls', None)
    if getattr(view, 'authentication_classes', None) != [] or getattr(view, 'permission_classes', None) != []:
        return None
    # Avoid caching personal searches and arbitrary format overrides.
    allowed = {
        '/api/public/pages/resolve/': {'path'},
        '/api/public/services/': {'offset','category','location','conditions','q'},
        '/api/public/employees/': {'offset','department','management','q'},
    }.get(request.path_info, set())
    if set(request.GET) - allowed or request.GET.get('q') or any(
            len(values) != 1 for _, values in request.GET.lists()):
        return None
    try:
        version = VERSION.read_text(encoding='ascii')
    except FileNotFoundError:
        invalidate()
        return None
    except OSError:
        return None
    # Prices can change at midnight without a CMS write.
    raw = '|'.join((version, str(timezone.localdate()), request.get_host(), request.get_full_path()))
    return 'public:v1:' + sha256(raw.encode()).hexdigest()


class PublicCache:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method not in ('GET','HEAD','OPTIONS'):
            response = self.get_response(request)
            # Covers bulk updates without ORM signals; never flush on login attempts.
            if (request.path_info.startswith(('/api/cms/', '/api/admin/', '/api/pages/'))
                    and 200 <= response.status_code < 300):
                invalidate()
            return response
        key = cache_key(request)
        if not key:
            return self.get_response(request)
        try:
            body = pages.get(key)
        except RedisError:
            log.warning('Public cache unavailable; serving origin')
            return self.get_response(request)
        if body is not None:
            headers = {'Cache-Control':'no-store','X-AOKB-Cache':'HIT','Allow':'GET, HEAD, OPTIONS'}
            if request.path_info not in ('/api/public/contact-directory/', '/api/public/services/'):
                headers.update({'Cache-Control':'private, no-store', 'Vary':'Cookie'})
            return HttpResponse(body, content_type='application/json', headers=headers)
        response = self.get_response(request)
        if (response.status_code == 200 and not response.streaming and not response.cookies
                and not request.session.accessed and response.get('Vary','').lower() in ('','cookie')
                and response.get('Content-Type') == 'application/json'
                and len(response.content) <= 2 * 1024 * 1024):
            # Retain CmsAPIView's private/no-store policy for browsers and intermediaries.
            response['X-AOKB-Cache'] = 'MISS'
            try:
                pages.setex(key, TTL[request.path_info], response.content)
            except RedisError:
                log.warning('Public cache write failed')
        return response
