from django.conf import settings
from django.http import JsonResponse


class CmsSchemaMaintenance:
    """Block obsolete writes until the revision-aware service is installed."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path.rstrip('/')
        protected = any(path == base or path.startswith(base + '/') for base in
                        ('/api/pages', '/api/admin/pages'))
        if settings.CMS_SCHEMA_MAINTENANCE and protected and request.method not in ('GET', 'HEAD', 'OPTIONS'):
            return JsonResponse({'error': {'code': 'cms_service_not_ready',
                                 'message': 'Page writes are paused until the CMS service is connected.'}}, status=503)
        return self.get_response(request)
