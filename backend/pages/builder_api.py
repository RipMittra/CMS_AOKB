"""Local prototype API, independent of the administrative interface."""
from django.conf import settings
from django.db import connection
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Page
from .serializers import PageSerializer


class DemoOnly(permissions.BasePermission):
    message = 'Локальный режим конструктора отключён.'

    def has_permission(self, request, view):
        # Browser requests carry Origin; reject cross-origin writes even though
        # this explicit local demo has no user/session authentication.
        origin = request.headers.get('Origin')
        expected = f'{request.scheme}://{request.get_host()}'
        return settings.BUILDER_DEMO_MODE and (not origin or origin == expected or origin in settings.BUILDER_DEMO_ORIGINS)


class BuilderPageList(generics.ListCreateAPIView):
    queryset = Page.objects.filter(employee_record__isnull=True)
    serializer_class = PageSerializer
    authentication_classes = []
    permission_classes = [DemoOnly]


class BuilderPageDetail(generics.RetrieveUpdateAPIView):
    queryset = Page.objects.filter(employee_record__isnull=True)
    serializer_class = PageSerializer
    authentication_classes = []
    permission_classes = [DemoOnly]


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
