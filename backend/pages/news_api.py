from django.db import transaction
from rest_framework.response import Response
from .cms_api import CmsAPIView
from .cms_service import CmsError, broad
from .models import NewsDirectory, Page, PagePublication, SiteConfiguration


def home_news(document):
    for block in (document or {}).get('blocks', []):
        if block.get('type') == 'news' and not block.get('hidden'):
            items = block.get('data', {}).get('items')
            if isinstance(items, list):
                return items
    return None


def initial_items():
    config = SiteConfiguration.objects.select_related('home_page').filter(pk=1).first()
    home = config.home_page if config and config.home_page_id else None
    if home is None:
        home = Page.objects.filter(slug='home', parent__isnull=True).first()
    if not home:
        return []
    draft = home_news(home.content)
    if draft is not None:
        return draft
    publication = PagePublication.objects.filter(page=home, is_active=True).first()
    return (home_news(publication.content) or []) if publication else []


def directory_data(directory):
    return {
        'items': directory.draft_items,
        'revision': directory.revision,
        'has_publication': directory.published_items is not None,
        'has_changes': directory.draft_items != directory.published_items,
    }


def validate_items(items):
    if not isinstance(items, list) or len(items) > 100:
        raise CmsError('validation_error', 'Допустимо до 100 карточек новостей.')
    limits = {
        'id': 160, 'title': 300, 'category': 200, 'date': 32, 'time': 32,
        'description': 10000, 'descriptionHtml': 30000, 'image': 2048,
        'linkUrl': 2048, 'imageFit': 16, 'bodyHtml': 120000,
    }
    for item in items:
        if not isinstance(item, dict) or set(item) - limits.keys() - {'pinned'}:
            raise CmsError('validation_error', 'Не удалось прочитать поля карточки новости.')
        for key, value in item.items():
            if key == 'pinned' and type(value) is bool:
                continue
            if key not in limits or not isinstance(value, str) or len(value) > limits[key]:
                raise CmsError('validation_error', 'Проверьте заполнение полей карточки новости.')


class CmsNewsDirectory(CmsAPIView):
    def get(self, request):
        if not broad(request.user):
            raise CmsError('permission_denied', 'Раздел доступен редактору и администратору.', 403)
        directory = NewsDirectory.objects.filter(pk=1).first()
        return Response(directory_data(directory or NewsDirectory(draft_items=initial_items(), revision=0)))

    @transaction.atomic
    def post(self, request):
        if not broad(request.user):
            raise CmsError('permission_denied', 'Раздел доступен редактору и администратору.', 403)
        payload = request.data
        if not isinstance(payload, dict) or type(payload.get('revision')) is not int:
            raise CmsError('validation_error', 'Некорректный запрос новостей.')
        action = payload.get('action')
        if action not in ('save', 'publish'):
            raise CmsError('validation_error', 'Выберите сохранение или публикацию.')
        directory, _ = NewsDirectory.objects.select_for_update().get_or_create(
            pk=1, defaults={'revision': 0, 'draft_items': initial_items},
        )
        if directory.revision != payload['revision']:
            raise CmsError('revision_conflict', 'Список изменился. Откройте актуальную версию.', 409)
        if action == 'save':
            items = payload.get('items')
            validate_items(items)
            directory.draft_items = items
        else:
            if not directory.revision:
                raise CmsError('validation_error', 'Сначала сохраните список новостей.')
            validate_items(directory.draft_items)
            if any(not item.get('title', '').strip() for item in directory.draft_items):
                raise CmsError('validation_error', 'Укажите заголовок каждой новости.')
            directory.published_items = directory.draft_items
        directory.revision += 1
        directory.save(update_fields=['draft_items', 'published_items', 'revision'])
        return Response(directory_data(directory))


class PublicNewsDirectory(CmsAPIView):
    authentication_classes = []

    def get(self, request):
        items = NewsDirectory.objects.filter(pk=1).values_list('published_items', flat=True).first()
        return Response({'items': items})
