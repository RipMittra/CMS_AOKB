"""One-time, draft-only transfer from https://aokb28.su/contact/ (checked 2026-12-16).

Run from the aokb-cms directory after reviewing the current draft:
Get-Content -Raw backend/scripts/import_contacts_draft_2026_12_16.py | docker compose exec -T backend python manage.py shell
The existing published block and PagePublication are never written.
"""
import copy
import uuid
from django.db import transaction
from pages.models import ContactDirectory
from pages.page_document import normalize_document

SOURCE = 'https://aokb28.su/contact/'
GENERAL = [
    ('Единый колл-центр', '', '+7 (4162) 222-888', '', ''),
    ('Приёмная главного врача', '', '8 (4162) 238-522', '', ''),
    ('Электронная почта для юридических лиц', '', '', 'AOKB@amurzdrav.ru', ''),
    ('Отделение платных медицинских услуг', '', '+7 (914) 550-03-23', '', ''),
    ('Горячая линия', '', '+7 (914) 041-50-66', '', ''),
    ('Областная консультативная поликлиника', '', '+7 914 550 03 23', '', ''),
    ('Стационар ГАУЗ АО «АОКБ»', '', '+7 914 550 03 13', '', ''),
    ('Областной перинатальный центр', '', '+7 914 557 41 03', '', ''),
]
DEPARTMENTS = [
    ('ОСП Благовещенская центральная районная поликлиника', '675028, Амурская обл., г. Благовещенск, ул. Воронкова, д.26', '8 (4162) 222-888', '', 'пн-пт 8.00–19.00, сб 8.00–13.00'),
    ('ОСП БЦРП — с. Чигири', '675520, Амурская область, Благовещенский мун. округ, с. Чигири, ул. Центральная, д.11', '8 (416) 223-83-54', '', 'Будни 8.00–19.00'),
    ('Врачебная амбулатория с. Марково', '675511, с. Марково, ул. 60 лет Октября, д.31', '8 (416) 223-82-09', '', 'Будни 8.00–15.15'),
    ('Отделение общей врачебной практики с. Сергеевка', '675513, с. Сергеевка, ул. Школьная, д. 54', '8 (416) 223-82-08', '', 'Будни 8.00–15.15'),
    ('ФАП с. Бибиково', '675513, с. Бибиково ул. Лесная, д. 1', '', '', ''),
    ('ФАП с. Верхнее-Благовещенское', 'г. Благовещенск, с. Верхнеблаговещенское, ул. Новая, 2Б', '8 (416) 223-82-11', '', ''),
    ('ФАП с. Грязнушка', 'с. Грязнушка, ул. Школьная, 14', '8 (416) 223-82-15', '', ''),
    ('ФАП с. Игнатьево', 'с. Игнатьево, ул. Дружная, 10', '8 (416) 223-82-17', '', ''),
    ('ФАП с. Кантон-Коммуна', 'с. Кантон-Коммуна, ул. 8 Марта, 10', '8 (416) 223-82-19', '', ''),
    ('ФАП с. Михайловка', 'с. Михайловка ул. Коммунальная, 6', '8 (416) 223-82-16', '', ''),
    ('ФАП с. Новотроицкое', 'с. Новотроицкое, ул. Гагарина, 6', '8 (416) 223-82-23', '', ''),
    ('ОСП Врачебная амбулатория с. Волково', 'с. Волково, ул. Почтовая, д.28', '8 (416) 239-04-68', '', ''),
    ('Врачебная амбулатория с. Усть-Ивановка', 'с. Усть-Ивановка, ул. Ленина, д.75', '8 (416) 223-82-10', '', ''),
    ('ФАП с. Владимировка', 'с. Владимировка, ул. Центральная, 26', '8 (416) 223-82-12', '', ''),
    ('ФАП с. Грибское', 'с. Грибское, ул. Медицинская, 15', '8 (416) 223-82-13', '', ''),
    ('ФАП с. Гродеково', 'с. Гродеково, ул. Центральная, 3', '8 (416) 223-82-14', '', ''),
    ('ФАП с. Дроново', 'с. Дроново, пер. Новый, 1', '', '', ''),
    ('ФАП с. Кани-Курган', 'с. Каникурган, ул. Центральная, 10А', '8 (416) 223-82-18', '', ''),
    ('ФАП с. Передовое', 'с. Передовое, ул. Центральная, 22А', '', '', ''),
    ('ФАП с. Ровное', 'с. Ровное, ул. Центральная, 24', '8 (416) 223-82-22', '', ''),
    ('Врачебная амбулатория с. Натальино', 'с. Натальино, ул. Центральная, 18/1', '8 (416) 223-82-21', '', ''),
    ('ОСП Врачебная амбулатория с. Новопетровка', 'с. Новопетровка, ул. Почтовая, д. 5', '8 (416) 223-82-07', '', ''),
    ('ФАП с. Новинка', 'с. Новинка, ул. Центральная, 31', '', '', ''),
    ('ФАП с. Прядчино', 'с. Прядчино ул. Центральная, 24', '8 (416) 223-82-24', '', ''),
]
ALIASES = {
    'Стационар ГАУЗ АО «АОКБ»': 'Стационар ГАУЗ АО "АОКБ"',
    'ОСП Благовещенская центральная районная поликлиника': 'ОСП Благовещенская центральная районная поликлиника — 675028, Амурская обл., г. Благовещенск, ул. Воронкова, д.26',
    'ОСП БЦРП — с. Чигири': 'ОСП Благовещенская центральная районная поликлиника — 675520, Амурская область, Благовещенский мун. округ, с. Чигири, ул. Центральная, д.11',
}

with transaction.atomic():
    directory = ContactDirectory.objects.select_for_update().get(pk=1)
    assert directory.revision == 4, 'Directory changed; review it before importing.'
    assert directory.draft_block == directory.published_block, 'Draft has manual changes; do not overwrite.'
    publication_before = copy.deepcopy(directory.published_block)
    previous = {entry['name']: entry for entry in directory.draft_block['data']['entries']}
    assert len(previous) == 13
    rows = []
    for scope, source_rows in [('general', GENERAL), ('department', DEPARTMENTS)]:
        for name, address, phone, email, hours in source_rows:
            old = previous.get(ALIASES.get(name, name), {})
            row = copy.deepcopy(old)
            row.update(id=old.get('id') or str(uuid.uuid5(uuid.NAMESPACE_URL, SOURCE + '#' + name)), name=name,
                       address=address, phone=phone, email=email, hours=hours, scope=scope)
            if old.get('methods'):
                row['methods'] = ([{'kind': 'phone', 'label': '', 'value': phone}] if phone else
                                  [{'kind': 'email', 'label': '', 'value': email}] if email else [])
            if scope == 'department':
                row['group'] = 'Обособленные подразделения'
                row['inHeader'] = False
            rows.append(row)
    assert len(rows) == 32 and len({row['id'] for row in rows}) == 32
    assert {row['id'] for row in previous.values()} <= {row['id'] for row in rows}, 'An old ID would be lost.'
    block = copy.deepcopy(directory.draft_block)
    block['data']['entries'] = rows
    directory.draft_block = normalize_document({'schemaVersion': 2, 'blocks': [block]})['blocks'][0]
    directory.revision += 1
    directory.save(update_fields=['draft_block', 'revision'])
    print('draft_entries', len(rows), 'added', len(rows)-len(previous), 'published_unchanged', directory.published_block == publication_before)
