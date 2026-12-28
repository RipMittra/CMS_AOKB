"""Compose four V3 drafts from the reviewed V2 snapshot. No publication."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from pages.cms_service import CmsError, broad, canonical_fields, lock_site, write_draft
from pages.models import Page
from .stage_patients_v2 import load_package, digest


REVIEWS = '/about/?tab_74-6f-70-69-63-73-2d-61-62-6f-75-74=about-media#section-about-media-article-0'


def block(uid, kind, name, children=None, **data):
    result = dict(id=uid, type=kind, name=name, data=data, style={}, responsive={})
    if children is not None:
        result['children'] = children
    return result


def group(uid, title, children, fold=False):
    data = dict(title=title)
    if fold:
        data.update(collapsible=True, presentation='disclosure')
    return block(uid, 'section', title, children, **data)


def docs(source, uid, title, items):
    out = deepcopy(source)
    out.update(id=uid, name=title)
    out['data'].update(title=title, items=items)
    return out


def walk(blocks):
    for b in blocks:
        yield b
        yield from walk(b.get('children', []))


def compose(source):
    pages = {k: deepcopy(v['content']['blocks']) for k, v in source.items()}
    result = {}

    def page(slug, title, before, panels):
        head = pages[slug][0]
        head['name'] = head['data']['text'] = title
        blocks = [head, *before, block('v3-'+slug, 'tabs', title, panels)]
        if slug != 'patients':
            blocks.append(pages[slug][-1])
        fields = canonical_fields(dict(title=title, slug=slug,
                                       content=dict(schemaVersion=2, blocks=blocks)))
        if fields['content']['blocks'] != blocks:
            raise CommandError('Потеря данных при обработке ' + slug)
        result[slug] = fields

    home, appt, stay = (pages[k] for k in ('patients', 'appointments', 'admission'))
    nav = {b['id']: b for b in walk(home[2:4]) if b['type'] == 'button'}
    def links(*keys):
        return [nav['pv2-'+key] for key in keys]

    nav['pv2-phone']['data']['text'] = 'Колл-центр 8 (4162) 222-888'
    nav['pv2-reviews']['data']['url'] = REVIEWS
    nav['pv2-staff']['data']['text'] = 'Найти специалиста'
    nav['pv2-link-prevention']['data']['text'] = 'Обследования и профилактика'
    nav['pv2-link-rights']['data']['text'] = 'Медицинская помощь, права и гарантии'
    for b in nav.values():
        b['name'] = b['data']['text']
    def strip(uid, keys):
        return block(uid, 'columns3', 'Быстрые ссылки', links(*keys))

    appt[2]['data']['text'] = 'Запись на приём для взрослых'
    appt[5]['data']['text'] = 'Запись на приём для детей'
    stay[8]['id'] = 'v3-maternity-link'
    page('patients', 'Пациентам', [
        home[1], strip('v3-actions', ['phone', 'staff', 'directions']),
        strip('v3-topics', ['link-prevention', 'link-pregnancy', 'link-rights'])
    ], [
        group('appointments', 'Приём в поликлинике', [*appt[1:-2], *links('prices')]),
        group('admission', 'Госпитализация', [*stay[1:10], stay[11]]),
        group('visits', 'Посещение больницы', [home[6], stay[10], home[7], home[8]]),
        group('info', 'Полезная информация', [home[5], home[10],
            group('v3-feedback', 'Оценить помощь с 18 лет', links('ambulatory','ward','reviews'), True),
            home[11], home[12]])
    ])

    prev, tests = pages['prevention'], pages['tests']
    intro, files, *media = prev[5]['children']
    topics = [('general', 'Общие рекомендации', 0, 6, [0,1,2]),
              ('family', 'Беременность и здоровье семьи', 6, 8, [3,4,5,6,7,8]),
              ('children', 'Здоровье и безопасность детей', 8, 11, [10,11]),
              ('other', 'Реабилитация и полезные материалы', 11, 19, [9])]
    recs = [intro]
    for key, title, start, end, indexes in topics:
        items = files['data']['items'][start:end]
        recs.append(group('v3-'+key, title, [
            docs(files, 'v3-files-'+key, 'Документы и памятки', items),
            *(media[i] for i in indexes)
        ], True))
    page('prevention', 'Обследования и профилактика', [prev[1]], [
        group('tests', 'Подготовка к исследованиям', tests[1:-1]),
        group('screening', 'Диспансеризация', prev[2]['children']),
        group('monitoring', 'Диспансерное наблюдение', prev[3]['children']),
        group('schools', 'Школы здоровья', prev[4]['children']),
        group('guides', 'Рекомендации специалистов', recs)
    ])

    preg = pages['pregnancy']
    files = preg[5]
    items = files['data']['items']
    page('pregnancy', 'Беременность и роды', [], [
        group('hospital', 'Госпитализация', [preg[1]]),
        group('preparation', 'Подготовка к родам', [preg[2], preg[10], preg[13]]),
        group('pregnancy', 'Беременность', [preg[3],
            docs(files,'v3-pregnancy-files','Документы и памятки',items[:5]), *preg[7:10]]),
        group('birth', 'Роды и материнство', [preg[14], preg[11], preg[12], preg[15]]),
        group('support', 'Поддержка семьи', [preg[4],
            docs(files,'v3-support-files','Поддержка семьи и консультации',items[5:])])
    ])

    rights, meds = pages['rights'], pages['medicines']
    special = block('v3-care', 'tabs', 'Виды помощи', [
        group(k, source[k]['title'], pages[k][1:-1])
        for k in ('high-tech','palliative','tourism')
    ])
    page('rights', 'Медицинская помощь, права и гарантии', [], [
        group('rights', 'Права пациента', [rights[1], rights[2], rights[-2]]),
        group('oms', 'Бесплатная помощь и ОМС', rights[3:9]),
        group('medicines', 'Лекарственное обеспечение', meds[1:-2]),
        group('special', 'Специализированная помощь', [special]),
        group('priority', 'Особые категории граждан', rights[9:11])
    ])
    check_transfer(source, result)
    for fields in result.values():
        for item in walk(fields['content']['blocks']):
            if item['type'] == 'image':
                item['data'].setdefault('openOriginal', True)
    return result


def check_transfer(source, result):
    def inventory(pages):
        values = Counter()
        for page in pages.values():
            for b in walk(page['content']['blocks']):
                kind, data = b['type'], b['data']
                if kind == 'documents':
                    values.update(digest(x) for x in data['items'])
                elif kind == 'button':
                    url = data['url']
                    if not url.startswith('/patients/'):
                        values[url] += 1
                elif kind not in ('heading','card','cardGroup','section','tabs','columns3'):
                    values[digest(data)] += 1
        return values
    old, new = inventory(source), inventory(result)
    # The two /specialists/ buttons on the former home and appointments pages merge.
    old['/specialists/'] -= 1
    old[REVIEWS] += old.pop('/about/reviews/')
    if old != new:
        raise CommandError(f'Расхождение материалов: {old-new}, {new-old}')
    for page in result.values():
        for b in walk(page['content']['blocks']):
            url = b['data'].get('url','')
            if url.startswith('/patients/') and url not in (
                '/patients/', '/patients/prevention/', '/patients/pregnancy/', '/patients/rights/'
            ):
                raise CommandError('Ссылка на резервную страницу: '+url)


class Command(BaseCommand):
    help = 'Сверить V2 и подготовить четыре черновика V3 без изменения меню и публикаций.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--editor')
        parser.add_argument('--backup', type=Path)

    def handle(self, *args, **opts):
        try:
            source, _ = load_package()
            self.stage(source, compose(source), opts)
        except CmsError as exc:
            raise CommandError(exc.message) from exc

    @transaction.atomic
    def stage(self, source, target, opts):
        if opts['apply']:
            if not opts['editor'] or not opts['backup']:
                raise CommandError('Укажите --editor и --backup.')
            user = get_user_model().objects.filter(username=opts['editor'], is_active=True).first()
            if not user or not broad(user):
                raise CommandError('Требуется действующий редактор.')
            lock_site(user)
        query = Page.objects.select_for_update()
        root = query.get(slug='patients', parent=None)
        before = {}
        for slug, base in source.items():
            page = root if slug == 'patients' else query.get(slug=slug, parent=root)
            if page.content != base['content'] or page.title != base['title']:
                raise CommandError('Версия отличается от V2. Сверьте черновик '+slug)
            before[slug] = dict(pk=page.pk, revision=page.draft_revision,
                                title=page.title, content=page.content)
        if not opts['apply']:
            self.stdout.write('Сверены 11 исходных страниц. Готовы 4 документа V3.')
            return
        backup = opts['backup'].resolve()
        if backup.is_relative_to(Path(settings.MEDIA_ROOT).resolve()):
            raise CommandError('Выберите путь вне медиатеки.')
        with backup.open('x', encoding='utf8') as fp:
            json.dump(before, fp, ensure_ascii=False, default=str)
        for slug, fields in target.items():
            old = before[slug]
            changes = {'title': fields['title'], 'content': fields['content']}
            write_draft(user, dict(operation_id=str(uuid.uuid4()),
                                   expected_revision=old['revision'], changes=changes),
                        pk=old['pk'])
            saved = query.get(pk=old['pk'])
            if saved.content != changes['content'] or saved.title != changes['title']:
                raise CommandError('Не совпадает записанная страница '+slug)
        self.stdout.write('Обновлены четыре черновика. Семь резервных страниц сохранены.')

