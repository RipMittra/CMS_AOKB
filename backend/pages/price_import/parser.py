"""Bounded tabular import. No inferred corrections to amounts or classification."""
import csv
import io
import re
import zipfile
from decimal import Decimal
from pathlib import Path

MAX_FILE = 20 * 1024 * 1024
MAX_ROWS = 20000
MAX_COLUMNS = 64
MAX_CELL = 8000

class ImportError(ValueError):
    pass

def string(value):
    if value is None:
        return ''
    value = str(value)
    if len(value) > MAX_CELL:
        raise ImportError('Слишком длинная ячейка.')
    return value

def amount(value):
    value = string(value).strip().replace('\u00a0', ' ').replace('\u202f', ' ')
    value = re.sub(r'\s*(?:руб\.?|₽)$', '', value, flags=re.I)
    # Only ordinary integers or grouped thousands; do not repair OCR digits.
    if not re.fullmatch(r'(?:[0-9]{1,10}|[0-9]{1,3}(?: [0-9]{3}){1,3})(?:[.,][0-9]{1,2})?', value):
        raise ImportError('Цена не распознана или имеет недопустимый формат.')
    result = Decimal(value.replace(' ', '').replace(',', '.'))
    if result >= Decimal('10000000000'):
        raise ImportError('Сумма превышает допустимую.')
    return result.quantize(Decimal('0.01'))

ALIASES = {
    'title': {'наименование услуги','наименование','название','title','name'},
    'code': {'код медицинской услуги','код услуги','код','code'},
    'amount': {'цена, руб.','цена','стоимость','стоимость, руб.','amount','price'},
    'unit': {'единица','единица измерения','unit'},
    'page': {'стр. pdf','страница pdf'},
    'category': {'категория','категория услуг'},
    'group': {'группа / организация','группа'},
    'section': {'раздел'},
    'subsection': {'подраздел'},
    'flags': {'контроль распознавания'},
}

def rows_from_table(table, sheet=''):
    header = next(table, None)
    if not header:
        raise ImportError('Таблица пуста.')
    names = [string(v).strip().casefold() for v in header]
    if len(names) > MAX_COLUMNS:
        raise ImportError('Слишком много столбцов.')
    mapping = {}
    for key, aliases in ALIASES.items():
        indexes = [i for i,n in enumerate(names) if n in aliases]
        if len(indexes)>1:
            raise ImportError('Повторяющийся столбец: '+key)
        if indexes:
            mapping[key] = indexes[0]
    if not {'title','amount'} <= mapping.keys():
        raise ImportError('Нужны столбцы наименования и цены.')
    result = []
    from .headings import Headings
    headings = Headings()
    for line, values in enumerate(table,2):
        if line > MAX_ROWS+1 or len(values)>MAX_COLUMNS:
            raise ImportError('Превышен размер таблицы.')
        if not any(v is not None and v!='' for v in values):
            continue
        def get(key):
            i = mapping.get(key)
            return string(values[i]) if i is not None and i<len(values) else ''
        title, code, raw_amount, unit = (get(k) for k in ('title','code','amount','unit'))
        category,group = get('category').strip(),get('group').strip()
        section,sub = get('section').strip(),get('subsection').strip()
        if category and category != headings.category:
            headings.category,headings.group = category,''
        if category or 'category' in mapping:
            if group or section or sub:
                headings.group=' / '.join(filter(None,(group,section,sub)))
        elif group or section or sub:
            parent = group or (section if 'group' not in mapping else '')
            if parent and parent != headings.category:
                headings.category,headings.group=parent,''
            child = ' / '.join(filter(None,(section if 'group' in mapping else '',sub)))
            if child:
                headings.group=child
        if not code.strip() and not raw_amount.strip():
            if not title.strip() and any((category,group,section,sub)):
                continue
            headings.read(title)
        flags = [f.strip() for f in get('flags').split(';') if f.strip() and f.strip().casefold() not in ('ok','успешно','нет')]
        if not title.strip() or len(title.strip())>500: flags.append('Проверьте название')
        if len(code.strip())>100 or len(unit.strip())>100: flags.append('Проверьте код или единицу')
        try: price=amount(raw_amount)
        except ImportError: price=None; flags.append('Проверьте цену')
        page=get('page').strip()
        result.append(dict(ordinal=len(result)+1,source_sheet=sheet,source_row=line,
            source_page=int(page) if page.isascii() and page.isdecimal() and 0<int(page)<=100000 else None,
            raw_code=code,raw_title=title,raw_amount=raw_amount,raw_unit=unit,
            raw_group=headings.path(),
            title=title.strip() if len(title.strip())<=500 else '',
            code=code.strip() if len(code.strip())<=100 else '',amount=price,
            unit=unit.strip() if len(unit.strip())<=100 else '',flags=flags))
    if not result: raise ImportError('Нет строк для импорта.')
    return result

def parse(data, filename):
    if not data or len(data)>MAX_FILE: raise ImportError('Файл пуст или больше 20 МиБ.')
    ext=Path(filename).suffix.lower()
    if ext=='.csv':
        try: decoded=data.decode('utf-8-sig')
        except UnicodeDecodeError as exc: raise ImportError('CSV должен быть в UTF-8.') from exc
        try:
            dialect=csv.Sniffer().sniff(decoded.splitlines()[0],delimiters=';,\t')
            return 'csv',rows_from_table(iter(csv.reader(io.StringIO(decoded),dialect,strict=True)))
        except (csv.Error, IndexError) as exc: raise ImportError('Некорректный CSV.') from exc
    if ext!='.xlsx': raise ImportError('Табличный парсер принимает Excel XLSX и CSV. Для PDF используется очередь распознавания.')
    # Bound expanded archive before openpyxl; never extract to filesystem.
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            infos=z.infolist()
            if len(infos)>1000 or sum(i.file_size for i in infos)>100*1024*1024 or any(i.flag_bits&1 for i in infos):
                raise ImportError('Слишком большой или защищённый XLSX.')
        from openpyxl import load_workbook
        wb=load_workbook(io.BytesIO(data),read_only=True,data_only=False,keep_links=False)
        try:
            sheet=wb['Прейскурант'] if 'Прейскурант' in wb.sheetnames else wb.active
            if len(wb.sheetnames)>1 and 'Прейскурант' not in wb.sheetnames:
                raise ImportError('Для многостраничного Excel назовите основной лист «Прейскурант».')
            if (sheet.max_column or 0)>MAX_COLUMNS or (sheet.max_row or 0)>MAX_ROWS+1:
                raise ImportError('Превышен размер таблицы.')
            return 'excel',rows_from_table(iter(sheet.values),sheet.title)
        finally: wb.close()
    except ImportError: raise
    except Exception as exc: raise ImportError('Не удалось прочитать XLSX.') from exc
