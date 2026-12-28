"""Common CMS gate. Object ownership and business rules remain in the services."""
import logging
from time import time

from django.conf import settings
from django.http import JsonResponse
from django.urls import path
from django.utils.cache import patch_vary_headers
from rest_framework.exceptions import APIException
from rest_framework.views import APIView

from .cms_service import CmsError, roles

log = logging.getLogger('django.security.cms')
PUBLIC = frozenset({
    '/api/auth/csrf/', '/api/auth/login/', '/api/auth/logout/', '/api/auth/me/',
    '/api/health/', '/api/database-health/',
})
READ = {'GET', 'HEAD', 'OPTIONS'}
AUTHOR_READ = {
    'api/cms/pages/', 'api/cms/pages/<int:pk>/', 'api/cms/allowed-parents/',
    'api/cms/link-options/', 'api/cms/employee-directory/',
    'api/pages/', 'api/pages/<int:pk>/', 'api/admin/pages/', 'api/admin/pages/<int:pk>/',
}
AUTHOR_WRITE = {('api/cms/pages/', 'POST'), ('api/cms/pages/<int:pk>/', 'PATCH')}


def cms_role(user):
    assigned = roles(user)
    return next(role for role in ('Administrator', 'Editor', 'Author') if role in assigned)


def touch_session(request):
    # Limit writes to one per minute. Anonymous site visits never renew CMS access.
    now = int(time())
    last = request.session.get('cms_activity', 0)
    if now - last >= 60:
        request.session['cms_activity'] = now
        request.session.set_expiry(settings.CMS_IDLE_SECONDS)


def authorize(request, route):
    role = cms_role(request.user)
    method = request.method
    if role == 'Author' and not ((method in READ and route in AUTHOR_READ)
                                 or (route, method) in AUTHOR_WRITE):
        raise CmsError('permission_denied', 'Недостаточно прав для этого раздела.', 403)
    if role != 'Administrator' and (route == 'api/cms/pages/<int:pk>/set-home/'
                                    or (route == 'api/cms/pages/<int:pk>/' and method == 'DELETE')):
        raise CmsError('permission_denied', 'Доступно только администратору.', 403)


def error_body(error):
    return {'error': {'code': error.code, 'message': error.message, 'details': {}}}


class AccessDenied(APIException):
    def __init__(self, error):
        self.status_code = error.status
        super().__init__(detail=error_body(error), code=error.code)


def cms_path(route, view_class, **kwargs):
    """Run after DRF authentication and CSRF, before any handler or serializer."""
    if not issubclass(view_class, APIView):
        raise TypeError('Expected a DRF class-based CMS view')

    class Protected(view_class):
        cms_protected = True

        def check_permissions(self, request):
            try:
                authorize(request, route)
            except CmsError as error:
                if error.status == 403:
                    log.warning('CMS access denied user=%s route=%s method=%s',
                                request.user.pk, route, request.method)
                if route in ('api/media/', 'api/documents/', 'api/videos/') and error.status == 401:
                    raise AccessDenied(CmsError('permission_denied', 'Требуется вход.', 403)) from error
                raise AccessDenied(error) from error
            super().check_permissions(request)
            touch_session(request)

    Protected.__name__ = view_class.__name__
    if route.startswith('api/admin/pages/'):
        Protected.http_method_names = ['get', 'head', 'options']
    return path(route, Protected.as_view(), **kwargs)


class RequireCmsPolicy:
    """An API outside the public namespace must opt into cms_path explicitly."""
    def __init__(self, get_response):
        self.get_response = get_response

    def process_view(self, request, view, args, kwargs):
        url = request.path_info
        if not url.startswith('/api/') or url.startswith('/api/public/') or url in PUBLIC:
            return None
        if not getattr(getattr(view, 'cls', None), 'cms_protected', False):
            log.error('Missing CMS access policy for %s', request.resolver_match.route)
            return JsonResponse({'detail': 'Доступ запрещён.'}, status=403)
        return None

    def __call__(self, request):
        response = self.get_response(request)
        if request.path_info.startswith('/api/') and not request.path_info.startswith('/api/public/'):
            match = getattr(request, 'resolver_match', None)
            if (request.method not in READ and match and
                    getattr(getattr(match.func, 'cls', None), 'cms_protected', False)):
                log.info('CMS mutation user=%s method=%s route=%s status=%s',
                         getattr(request.user, 'pk', None), request.method, match.route, response.status_code)
            response['Cache-Control'] = 'private, no-store'
            patch_vary_headers(response, ['Cookie'])
        return response
