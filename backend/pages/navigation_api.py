from urllib.parse import urlsplit

from django.db import transaction
from rest_framework.response import Response

from .cms_api import CmsAPIView
from .cms_service import CmsError, broad, lock_site
from .models import PagePublication, SiteConfiguration


SECTIONS = (
    ('patients', 'Пациентам'), ('specialists', 'Специалистам'), ('about', 'О больнице'),
    ('services', 'Услуги'), ('centers', 'Центры'), ('contacts', 'Контакты'),
)


def require(condition):
    if not condition:
        raise CmsError('validation_error', 'Проверьте подписи и ссылки меню.')


def valid_target(target):
    require(isinstance(target, dict))
    if set(target) == {'pageId'}:
        require(type(target['pageId']) is int and 0 < target['pageId'] < 2**63)
        return
    require(set(target) == {'url'})
    url = target['url']
    require(isinstance(url, str) and 0 < len(url) <= 2048 and not any(c.isspace() or c == '\\' or ord(c) < 32 for c in url))
    try:
        parsed = urlsplit(url)
        require(parsed.scheme == 'https' and bool(parsed.hostname) and not parsed.username and not parsed.password)
    except ValueError:
        require(False)


def validate_menu(sections):
    require(isinstance(sections, list) and len(sections) == len(SECTIONS))
    for section, (key, title) in zip(sections, SECTIONS):
        require(isinstance(section, dict) and set(section) == {'id', 'target', 'groups'} and section['id'] == key)
        valid_target(section['target'])
        groups = section['groups']
        require(isinstance(groups, list) and len(groups) <= 12)
        for group in groups:
            require(isinstance(group, dict) and set(group) == {'title', 'links'})
            require(isinstance(group['title'], str) and 0 < len(group['title'].strip()) <= 120)
            require(isinstance(group['links'], list) and len(group['links']) <= 30)
            for link in group['links']:
                require(isinstance(link, dict) and set(link) == {'title', 'target'})
                require(isinstance(link['title'], str) and 0 < len(link['title'].strip()) <= 120)
                valid_target(link['target'])


class CmsNavigation(CmsAPIView):
    def get(self, request):
        if not broad(request.user):
            raise CmsError('permission_denied', 'Недостаточно прав для изменения меню.', 403)
        return self.state(SiteConfiguration.objects.filter(pk=1).first())

    def state(self, site):
        return Response(dict(menu=site.navigation_draft if site else None,
                             revision=site.navigation_revision if site else 0,
                             has_changes=bool(site and site.navigation_draft != site.navigation_published)))

    @transaction.atomic
    def post(self, request):
        if not broad(request.user):
            raise CmsError('permission_denied', 'Недостаточно прав для изменения меню.', 403)
        site, user = lock_site(request.user)
        if not broad(user):
            raise CmsError('permission_denied', 'Недостаточно прав для изменения меню.', 403)
        data = request.data
        require(isinstance(data, dict) and type(data.get('revision')) is int and data.get('action') in ('save', 'publish'))
        if data['revision'] != site.navigation_revision:
            raise CmsError('revision_conflict', 'Меню изменилось. Откройте актуальную версию.', 409)
        if data['action'] == 'save':
            validate_menu(data.get('menu'))
            site.navigation_draft = data['menu']
        else:
            validate_menu(site.navigation_draft)
            site.navigation_published = site.navigation_draft
        site.navigation_revision += 1
        site.save(update_fields=['navigation_draft', 'navigation_published', 'navigation_revision'])
        return self.state(site)


class PublicNavigation(CmsAPIView):
    authentication_classes = []

    def get(self, request):
        menu = SiteConfiguration.objects.filter(pk=1).values_list('navigation_published', flat=True).first()
        if menu is None:
            return Response({'menu': None})
        targets = [section['target'] for section in menu] + [link['target'] for section in menu for group in section['groups'] for link in group['links']]
        paths = dict(PagePublication.objects.filter(is_active=True, page_id__in=[t['pageId'] for t in targets if 'pageId' in t]).values_list('page_id', 'path'))

        def resolve(target):
            return target.get('url') or paths.get(target.get('pageId'))

        result = []
        for section, (key, title) in zip(menu, SECTIONS):
            groups = []
            for group in section['groups']:
                links = [dict(title=link['title'], to=path) for link in group['links'] if (path := resolve(link['target']))]
                if links:
                    groups.append(dict(title=group['title'], links=links))
            result.append(dict(id=key, title=title, to=resolve(section['target']), groups=groups or None))
        return Response({'menu': result})
