"""Stage the V3 patient menu without publishing pages or changing other sections."""
import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from pages.cms_service import CmsError, lock_site
from pages.models import Page
from pages.navigation_api import CmsNavigation, topics, validate_menu


def patient_menu(pages):
    groups = []
    for slug, count in [('patients', 4), ('prevention', 5), ('pregnancy', 5), ('rights', 8)]:
        page = pages[slug]
        panels = topics(page.content)
        if len(panels) != count or panels[0]['tabId'] != 'v3-' + slug:
            raise CommandError('Проверьте вкладки страницы ' + page.title)
        links = []
        if slug != 'patients':
            links.append(dict(title=page.title, target=dict(pageId=page.pk)))
        links.extend(dict(title=t['title'], target=dict(pageId=page.pk, topicId=t['id']))
                     for t in panels)
        groups.append(dict(title='Приём и посещение' if slug == 'patients' else page.title,
                           links=links))
    return dict(id='patients', target=dict(pageId=pages['patients'].pk), groups=groups)


class Command(BaseCommand):
    help = 'Подготовить черновик меню «Пациентам» V3 без публикации.'

    def add_arguments(self, parser):
        parser.add_argument('--editor', required=True)
        parser.add_argument('--revision', type=int, required=True)
        parser.add_argument('--backup', type=Path)
        parser.add_argument('--apply', action='store_true')

    @transaction.atomic
    def handle(self, *args, **opts):
        user = get_user_model().objects.get(username=opts['editor'], is_active=True)
        site, user = lock_site(user)
        if site.navigation_revision != opts['revision'] or site.navigation_draft != site.navigation_published:
            raise CommandError('Меню изменилось или содержит несохранённые для публикации правки.')
        root = Page.objects.get(parent=None, slug='patients')
        pages = {p.slug: p for p in Page.objects.filter(parent=root)}
        pages['patients'] = root
        menu = deepcopy(site.navigation_draft)
        if not menu or menu[0]['id'] != 'patients' or menu[0].get('hidden'):
            raise CommandError('Проверьте видимость и порядок разделов.')
        menu[0] = patient_menu(pages)
        validate_menu(menu)
        if menu == site.navigation_draft or not opts['apply']:
            self.stdout.write('Запись не требуется или не запрошена.')
            return
        path = opts['backup']
        if not path or path.resolve().is_relative_to(Path(settings.MEDIA_ROOT).resolve()):
            raise CommandError('Выберите резервный файл вне медиатеки.')
        with path.open('x', encoding='utf8') as fp:
            json.dump(dict(revision=site.navigation_revision, menu=site.navigation_draft), fp, ensure_ascii=False)
        request = SimpleNamespace(user=user, data=dict(action='save', revision=site.navigation_revision, menu=menu))
        try:
            CmsNavigation().post(request)
        except CmsError as exc:
            raise CommandError(exc.message) from exc
        original = site.navigation_published
        site.refresh_from_db()
        if site.navigation_published != original or site.navigation_draft != menu:
            raise CommandError('Сверка меню не прошла. Изменения отменены.')
        self.stdout.write(f'Черновик меню сохранён. Редакция {site.navigation_revision}.')

