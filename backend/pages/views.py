from .cms_access import cms_role, error_body, touch_session
from .cms_service import CmsError
from django.shortcuts import render
from django.http import JsonResponse

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Page
from .serializers import PageSerializer, PublicPageSerializer

from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated

def home(request):
    return render(request, 'pages/home.html')


def api_health(request):
    return JsonResponse({
        'status': 'success',
        'message': 'Django API работает!',
        'project': 'WebProject'
    })


@api_view(['GET'])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def csrf_token(request):
    return Response({
        'detail': 'CSRF-токен получен.',
        'csrfToken': get_token(request)
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def auth_login(request):
    # DRF SessionAuthentication checks CSRF only for authenticated sessions;
    # login must protect the anonymous session transition as well.
    from rest_framework.authentication import CSRFCheck
    check = CSRFCheck(lambda req: None)
    check.process_request(request)
    if check.process_view(request, None, (), {}):
        return Response({'error': {'code': 'csrf_failed', 'message': 'Проверка CSRF не пройдена.', 'details': {}}}, status=403)
    username = request.data.get('username')
    password = request.data.get('password')

    if not username or not password:
        return Response(
            {'detail': 'Введите логин и пароль.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = authenticate(
        request,
        username=username,
        password=password
    )

    if user is None:
        return Response(
            {'detail': 'Неверный логин или пароль.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not user.is_active:
        return Response(
            {'detail': 'Учётная запись отключена.'},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        cms_role(user)
    except CmsError:
        return Response({'detail': 'Доступ к CMS не назначен.'}, status=403)
    login(request, user)
    touch_session(request)

    return Response({
        'detail': 'Вход выполнен успешно.'
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def auth_logout(request):
    logout(request)

    return Response({
        'detail': 'Выход выполнен успешно.'
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def auth_me(request):
    user = request.user

    try:
        role = cms_role(user)
    except CmsError as error:
        return Response(error_body(error), status=error.status)
    touch_session(request)

    return Response({
        'id': user.id,
        'username': user.username,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'role': role,
        'is_staff': user.is_staff,
        'is_superuser': user.is_superuser
    })

# -----------------------------------------
# Вспомогательные проверки ролей
# -----------------------------------------

def is_administrator(user):
    return (
        user.is_superuser
        or user.groups.filter(name='Administrator').exists()
    )


def is_editor(user):
    return (
        is_administrator(user)
        or user.groups.filter(name='Editor').exists()
    )


# -----------------------------------------
# Публичный API
# -----------------------------------------

class PublicPageListAPIView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = PublicPageSerializer

    def get_queryset(self):
        return Page.objects.filter(is_published=True)


class PublicPageDetailAPIView(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = PublicPageSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        return Page.objects.filter(is_published=True)


# -----------------------------------------
# Административный API
# -----------------------------------------

class AdminPageListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = PageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if is_editor(user):
            return Page.objects.all()

        return Page.objects.filter(created_by=user)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def create(self, request, *args, **kwargs):
        if not (
            is_editor(request.user)
            or request.user.groups.filter(name='Author').exists()
        ):
            return Response(
                {'detail': 'Недостаточно прав для создания страницы.'},
                status=status.HTTP_403_FORBIDDEN
            )

        return super().create(request, *args, **kwargs)



class AdminPageDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if is_editor(user):
            return Page.objects.all()

        return Page.objects.filter(created_by=user)

    def update(self, request, *args, **kwargs):
        user = request.user

        # Редактор и администратор могут редактировать любые страницы
        if is_editor(user):
            return super().update(request, *args, **kwargs)

        # Автор может редактировать только собственный черновик
        page = self.get_object()

        if (
            user.groups.filter(name='Author').exists()
            and page.created_by_id == user.id
            and not page.is_published
        ):
            return super().update(request, *args, **kwargs)

        return Response(
            {'detail': 'Вы можете редактировать только собственные черновики.'},
            status=status.HTTP_403_FORBIDDEN
        )

    def destroy(self, request, *args, **kwargs):
        if not is_administrator(request.user):
            return Response(
                {'detail': 'Удаление доступно только администратору.'},
                status=status.HTTP_403_FORBIDDEN
            )

        return super().destroy(request, *args, **kwargs)


# -----------------------------------------
# Публикация страниц
# -----------------------------------------

class PagePublishAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        if not is_editor(request.user):
            return Response(
                {'detail': 'Публикация доступна только редактору и администратору.'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            page = Page.objects.get(pk=pk)
        except Page.DoesNotExist:
            return Response(
                {'detail': 'Страница не найдена.'},
                status=status.HTTP_404_NOT_FOUND
            )

        page.published_content = page.content
        page.is_published = True
        page.save()

        return Response(PageSerializer(page).data)

    def delete(self, request, pk):
        if not is_editor(request.user):
            return Response(
                {'detail': 'Снятие с публикации доступно только редактору и администратору.'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            page = Page.objects.get(pk=pk)
        except Page.DoesNotExist:
            return Response(
                {'detail': 'Страница не найдена.'},
                status=status.HTTP_404_NOT_FOUND
            )

        page.is_published = False
        page.save()

        return Response(
            {'detail': 'Страница снята с публикации.'},
            status=status.HTTP_200_OK
        )
