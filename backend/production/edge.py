from ipaddress import ip_address

from django.conf import settings
from django.http import JsonResponse


class ClientAddress:
    """Only the isolated Nginx peer can assert a visitor address."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        meta = request.META
        if meta.get('REMOTE_ADDR') == settings.GATEWAY_IP:
            try:
                meta['REMOTE_ADDR'] = str(ip_address(meta['HTTP_X_REAL_IP']))
            except (KeyError, ValueError):
                return JsonResponse({'detail': 'Invalid gateway address'}, status=400)
            meta['wsgi.url_scheme'] = 'https'
        elif not (request.method in ('GET', 'HEAD') and
                  (request.path_info.startswith('/api/public/') or
                   request.path_info in ('/api/database-health/', '/api/health/'))):
            return JsonResponse({'detail': 'Gateway required'}, status=403)
        return self.get_response(request)
