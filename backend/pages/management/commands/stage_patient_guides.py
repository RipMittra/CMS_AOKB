"""Extend the patients draft only. Never replace existing blocks."""
import copy
import hashlib
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from pages.page_document import normalize_document


def extend(document, media):
    result = copy.deepcopy(document)
    guides = json.loads(Path(__file__).with_name('patient_guides.json').read_text(encoding='utf-8-sig'))

    def walk(nodes):
        for node in nodes:
            yield node
            yield from walk(node.get('children', []))

    index = {node['id']: node for node in walk(result['blocks'])}
    tabs = index.get('topics-patients')
    if not tabs or tabs['type'] != 'tabs' or tabs.get('locked'):
        raise CommandError('Проверьте структуру и блокировку тем страницы.')
    sources = tabs['data'].setdefault('sourceUrls', [])
    for guide in guides:
        block = guide['block']
        target = 'patients-useful' if block['id'] == 'pt-guide-46' else 'patients-admission'
        parent = index.get(target)
        if not parent or parent not in tabs['children'] or parent.get('locked'):
            raise CommandError('Раздел изменён или заблокирован.')
        if any(node['id'] in index for node in walk([block])) or any(
            child['data'].get('title') == block['data']['title'] for child in parent['children']
        ):
            raise CommandError('Материал уже есть в черновике: ' + block['name'])
        for child in block['children']:
            data = child['data']
            urls = [data.get('src'), data.get('url')] + [item['url'] for item in data.get('items', [])]
            for url in filter(None, urls):
                path = media / url.removeprefix('/media/')
                if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != path.stem:
                    raise CommandError('Проверьте файл ' + url)
        parent['children'].append(block)
        if guide['source'] not in sources:
            sources.append(guide['source'])
    if normalize_document(result) != result:
        raise CommandError('Обновление изменило бы формат исходной страницы.')
    return result


class Command(BaseCommand):
    help = 'Добавить памятки в черновик «Пациентам» без публикации.'

    def add_arguments(self, parser):
        parser.add_argument('--expected-revision', required=True, type=int)
        parser.add_argument('--backup', required=True, type=Path)

    @transaction.atomic
    def handle(self, *args, **options):
        from pages.models import Page
        page = Page.objects.select_for_update().get(slug='patients', parent__isnull=True)
        if page.draft_revision != options['expected_revision']:
            raise CommandError('Черновик изменился. Сначала сверьте новые правки.')
        result = extend(page.content, Path(settings.MEDIA_ROOT))
        with options['backup'].open('x', encoding='utf-8') as backup:
            json.dump(page.content, backup, ensure_ascii=False)
        page.content = result
        page.draft_revision += 1
        page.save(update_fields=['content', 'draft_revision', 'updated_at'])
        self.stdout.write('Памятки добавлены в черновик. Публикация не менялась.')
