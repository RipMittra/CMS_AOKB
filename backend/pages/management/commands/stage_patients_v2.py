"""Install the reviewed Patients V2 package through the CMS draft service."""
import hashlib
import json
import uuid
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from pages.cms_service import CmsError, broad, canonical_fields, lock_site, write_draft
from pages.models import Page, PagePublication


PACKAGE = Path(__file__).with_name('patients_v2')


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(raw.encode()).hexdigest()


def load_package():
    manifest = json.loads((PACKAGE / 'manifest.json').read_text(encoding='utf-8'))
    pages = {}
    for slug, expected in manifest['pages'].items():
        source = json.loads((PACKAGE / (slug + '.json')).read_text(encoding='utf-8'))
        if source['slug'] != slug or digest(source) != expected:
            raise CommandError(f'Изменён файл страницы {slug}. Проверьте комплект.')
        pages[slug] = canonical_fields(dict(
            title=source['title'], slug=slug,
            content={'schemaVersion': source['schemaVersion'], 'blocks': source['blocks']},
        ))
    if len(pages) != 11 or 'patients' not in pages:
        raise CommandError('Неполный комплект страниц.')
    root = Path(settings.MEDIA_ROOT).resolve()
    for url, expected in manifest['media'].items():
        file = (root / url.removeprefix('/media/')).resolve()
        if not file.is_relative_to(root) or not file.is_file():
            raise CommandError(f'В медиатеке нет файла {url}')
        with file.open('rb') as stream:
            hasher = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                hasher.update(chunk)
        if hasher.hexdigest() != expected:
            raise CommandError(f'Изменилось вложение {url}')
    return pages, manifest['accepted']


class Command(BaseCommand):
    help = 'Проверить комплект «Пациентам» V2. Запись только с --apply, без публикации.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--editor', help='Имя пользователя CMS с правом редактирования')
        parser.add_argument('--expected-revision', type=int)
        parser.add_argument('--backup', type=Path)

    def handle(self, *args, **opts):
        try:
            pages, accepted = load_package()
            self.stage(pages, accepted, opts)
        except CmsError as exc:
            raise CommandError(exc.message) from exc

    @transaction.atomic
    def stage(self, pages, accepted, opts):
        apply = opts['apply']
        if apply:
            if not all(opts[k] for k in ('editor', 'expected_revision', 'backup')):
                raise CommandError('Укажите --editor, --expected-revision и --backup.')
            user = get_user_model().objects.filter(username=opts['editor']).first()
            if not user or not broad(user):
                raise CommandError('Для записи нужен действующий редактор или администратор CMS.')
            lock_site(user)
        query = Page.objects.filter(parent=None, slug='patients')
        root = (query.select_for_update() if apply else query).first()
        if not root or digest(root.content) not in accepted:
            raise CommandError('Исходная страница не совпадает с проверенной. Сверьте ручные изменения.')
        if apply and root.draft_revision != opts['expected_revision']:
            raise CommandError('Редакция страницы изменилась. Запись отменена.')
        home = pages.pop('patients')
        occupied = Page.objects.filter(parent=root, slug__in=pages)
        paths = [f'/patients/{slug}/' for slug in pages]
        if occupied.exists() or PagePublication.objects.filter(path__in=paths).exists():
            raise CommandError('Один из дочерних адресов уже занят. Страницы не заменены.')
        if not apply:
            self.stdout.write(f'Исходный черновик проверен. Редакция {root.draft_revision}. Записи не было.')
            return
        backup = opts['backup'].resolve()
        if backup.is_relative_to(Path(settings.MEDIA_ROOT).resolve()):
            raise CommandError('Сохраните резервную копию за пределами публичной медиатеки.')
        with backup.open('x', encoding='utf-8') as stream:
            json.dump(root.content, stream, ensure_ascii=False)
        for fields in pages.values():
            write_draft(user, dict(fields, parent=root.pk, client_id=str(uuid.uuid4()),
                                   operation_id=str(uuid.uuid4())))
        write_draft(user, dict(operation_id=str(uuid.uuid4()), expected_revision=root.draft_revision,
                               changes={'content': home['content']}), pk=root.pk)
        self.stdout.write('Создано 10 дочерних черновиков и обновлён корневой. Меню и публикации сохранены.')
