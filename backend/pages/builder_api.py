"""Authenticated compatibility reads and database health."""
from django.db import connection
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from .cms_api import CmsPages, CmsPage


class BuilderPageList(CmsPages):
    """Use the CMS role checks and draft contract; obsolete writes stay closed."""
    http_method_names = ['get', 'head', 'options']


class BuilderPageDetail(CmsPage):
    http_method_names = ['get', 'head', 'options']


class DatabaseHealth(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
                cursor.fetchone()
            return Response({'status': 'ok', 'database': connection.vendor})
        except Exception:
            return Response({'status': 'unavailable'}, status=503)
