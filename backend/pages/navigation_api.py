from .public_urls import tab_key, public_id
from urllib.parse import urlsplit, urlencode

from django.db import transaction
from rest_framework.response import Response

from .cms_api import CmsAPIView
from .cms_service import CmsError, broad, lock_site
from .models import Page, PagePublication, SiteConfiguration


def topics(document):
    result = []
    def walk(blocks, parents=()):
        for block in blocks:
            if block.get('hidden'):
                continue
            if block.get('type') == 'tabs':
                for panel in block.get('children', []):
                    if panel.get('hidden'):
                        continue
                    result.append(dict(id=panel['id'], title=panel.get('data', {}).get('title') or panel.get('name', 'Тема'),
                                       tabId=block['id'], parents=parents))
                    walk(panel.get('children', []), parents + ((block['id'], panel['id']),))
            else:
                walk(block.get('children', []), parents)
    walk((document or {}).get('blocks', []))
    return result


def destination(target, publications):
    if 'url' in target:
        return target['url']
    pub = publications.get(target.get('pageId'))
    if pub is None:
        return None
    if 'topicId' not in target:
        return pub.path
    topic = next((t for t in topics(pub.content) if t['id'] == target['topicId']), None)
    if topic is None:
        return None
    chain = (*topic['parents'], (topic['tabId'], topic['id']))
    return pub.path + '?' + urlencode([
        (tab_key(tab), public_id(panel))
        for tab, panel in chain
    ])


SECTIONS = (
    ('patients', 'Пациентам'), ('specialists', 'Специалистам'), ('about', 'О больнице'),
    ('services', 'Услуги'), ('centers', 'Центры'), ('contacts', 'Контакты'),
)


def require(condition):
    if not condition:
        raise CmsError('validation_error', 'Проверьте подписи и ссылки меню.')


def valid_target(target):
    require(isinstance(target, dict))
    if set(target) in ({'pageId'}, {'pageId', 'topicId'}):
        require(type(target['pageId']) is int and 0 < target['pageId'] < 2**63)
        if 'topicId' in target:
            require(isinstance(target['topicId'], str) and 0 < len(target['topicId']) <= 200)
        return
    require(set(target) == {'url'})
    url = target['url']
    # The moderated reviews page is a dedicated route without a CMS page ID.
    if url == '/about/reviews/':
        return
    require(isinstance(url, str) and 0 < len(url) <= 2048 and not any(c.isspace() or c == '\\' or ord(c) < 32 for c in url))
    try:
        parsed = urlsplit(url)
        require(parsed.scheme == 'https' and bool(parsed.hostname) and not parsed.username and not parsed.password)
    except ValueError:
        require(False)


def validate_menu(sections):
    require(isinstance(sections, list) and len(sections) == len(SECTIONS))
    for section, (key, title) in zip(sections, SECTIONS):
        require(isinstance(section, dict) and {'id', 'target', 'groups'} <= set(section) <= {'id', 'target', 'groups', 'hidden'} and section['id'] == key)
        require('hidden' not in section or type(section['hidden']) is bool)
        valid_target(section['target'])
        groups = section['groups']
        require(isinstance(groups, list) and len(groups) <= 12)
        for group in groups:
            require(isinstance(group, dict) and set(group) == {'title', 'links'})
            require(isinstance(group['title'], str) and 0 < len(group['title'].strip()) <= 120)
            require(isinstance(group['links'], list) and len(group['links']) <= 30)
            for link in group['links']:
                require(isinstance(link, dict) and {'title', 'target'} <= set(link) <= {'title', 'target', 'hidden'})
                require('hidden' not in link or type(link['hidden']) is bool)
                require(isinstance(link['title'], str) and 0 < len(link['title'].strip()) <= 120)
                valid_target(link['target'])


class CmsNavigation(CmsAPIView):
    def get(self, request):
        if not broad(request.user):
            raise CmsError('permission_denied', 'Недостаточно прав для изменения меню.', 403)
        return self.state(SiteConfiguration.objects.filter(pk=1).first())

    def state(self, site):
        from .cms_service import path_for
        published = {p.page_id: p for p in PagePublication.objects.filter(is_active=True)}
        pages = [dict(id=p.pk, title=p.title, path=path_for(p), state='published' if p.pk in published and published[p.pk].source_revision == p.draft_revision else 'draft', topics=topics(p.content)) for p in Page.objects.filter(employee_record__isnull=True).order_by('title')]
        return Response(dict(menu=site.navigation_draft if site else None,
                             pages=pages,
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
            publications = {p.page_id: p for p in PagePublication.objects.filter(is_active=True, page__employee_record__isnull=True)}
            for section in site.navigation_draft:
                if section.get('hidden'):
                    continue
                if destination(section['target'], publications) is None:
                    raise CmsError('unpublished_destination', 'Сначала опубликуйте связанные страницы и темы. Меню не изменено.', 409)
                for group in section['groups']:
                    for link in group['links']:
                        if not link.get('hidden'):
                            if destination(link['target'], publications) is None:
                                raise CmsError('unpublished_destination', 'Сначала опубликуйте связанные страницы и темы. Меню не изменено.', 409)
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
        publications = {p.page_id: p for p in PagePublication.objects.filter(is_active=True, page__employee_record__isnull=True, page_id__in=[t['pageId'] for t in targets if 'pageId' in t])}

        def resolve(target):
            return destination(target, publications)

        result = []
        for section, (key, title) in zip(menu, SECTIONS):
            if section.get('hidden'):
                continue
            groups = []
            for group in section['groups']:
                links = [dict(title=link['title'], to=path) for link in group['links'] if not link.get('hidden') and (path := resolve(link['target']))]
                if links:
                    groups.append(dict(title=group['title'], links=links))
            result.append(dict(id=key, title=title, to=resolve(section['target']), groups=groups or None))
        return Response({'menu': result})
