"""Bounded CSV/ZIP reader; no Django dependency or extraction to disk."""
import csv
import hashlib
import io
import re
import stat
import zipfile
from dataclasses import dataclass
from datetime import datetime

OID = '1.2.643.5.1.13.13.11.1070'
NAME = 'Номенклатура медицинских услуг'
MAX_UPLOAD = 10 * 1024 * 1024
MAX_CSV = 32 * 1024 * 1024
MAX_ROWS = 100_000
HEADERS = {'ID', 'S_CODE', 'NAME', 'REL', 'DATEOUT'}


class NsiError(ValueError):
    pass


def validate_identity(oid, version):
    if oid != OID:
        raise NsiError('Поддерживается только номенклатура медицинских услуг.')
    if not isinstance(version, str) or not re.fullmatch(r'[0-9]{1,9}(?:\.[0-9]{1,9}){0,7}', version):
        raise NsiError('Укажите номер версии НСИ (например, 2.10).')


def version_key(version):
    parts = tuple(map(int, version.split('.')))
    return parts + (0,) * (8 - len(parts))


def normalize_code(value):
    return value.strip().upper().translate(str.maketrans('АВ', 'AB'))


def verify_filename(name, oid, version):
    # Generic names are accepted only with explicit metadata; recognizable
    # official filenames must agree with the supplied metadata.
    match = re.fullmatch(r'(\d+(?:\.\d+)+)_(\d+(?:\.\d+)*)(?:_csv)?\.(?:csv|zip)', name, re.I)
    if match and match.groups() != (oid, version):
        raise NsiError('OID или версия в имени файла не совпадают с выбранными.')


@dataclass
class Parsed:
    rows: list
    checksum: str
    stats: dict


def parse_source(data, filename, oid, version):
    validate_identity(oid, version)
    if not isinstance(data, bytes) or not data or len(data) > MAX_UPLOAD:
        raise NsiError('Файл пуст или превышает 10 МиБ.')
    verify_filename(filename, oid, version)
    if filename.lower().endswith('.zip'):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) != 1:
                    raise NsiError('ZIP должен содержать ровно один CSV.')
                entry = entries[0]
                if (entry.is_dir() or '/' in entry.filename or '\\' in entry.filename
                        or not entry.filename.lower().endswith('.csv')
                        or stat.S_ISLNK(entry.external_attr >> 16)
                        or entry.flag_bits & 1 or entry.file_size > MAX_CSV):
                    raise NsiError('Недопустимый элемент ZIP.')
                verify_filename(entry.filename, oid, version)
                with archive.open(entry) as stream:
                    raw = stream.read(MAX_CSV + 1)
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError) as exc:
            raise NsiError('Не удалось прочитать ZIP.') from exc
    elif filename.lower().endswith('.csv'):
        raw = data
    else:
        raise NsiError('Допустимы только CSV и ZIP с CSV.')
    if len(raw) > MAX_CSV:
        raise NsiError('Распакованный CSV превышает 32 МиБ.')
    try:
        reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), delimiter=';', strict=True)
        if set(reader.fieldnames or []) != HEADERS or len(reader.fieldnames or []) != len(HEADERS):
            raise NsiError('Ожидаются ID;S_CODE;NAME;REL;DATEOUT.')
        records, ids, active_codes = [], set(), set()
        for row in reader:
            line = reader.line_num
            if len(records) >= MAX_ROWS:
                raise NsiError('Превышено ограничение количества строк.')
            if None in row or any(v is None or '\x00' in v for v in row.values()):
                raise NsiError(f'Строка {line}: некорректная структура.')
            if not re.fullmatch(r'[0-9]{1,19}', row['ID']):
                raise NsiError(f'Строка {line}: некорректный ID.')
            external_id = int(row['ID'])
            if not 0 < external_id <= 9223372036854775807 or external_id in ids:
                raise NsiError(f'Строка {line}: недопустимый или повторный ID.')
            ids.add(external_id)
            code, name = row['S_CODE'], row['NAME']
            normalized = normalize_code(code)
            if len(code) > 100 or len(normalized) > 100 or not name.strip() or len(name) > 10000:
                raise NsiError(f'Строка {line}: недопустимый код или название.')
            if row['REL'] not in ('0', '1'):
                raise NsiError(f'Строка {line}: REL должен быть 0 или 1.')
            active = row['REL'] == '1'
            try:
                date_out = datetime.strptime(row['DATEOUT'], '%d.%m.%Y').date() if row['DATEOUT'] else None
            except ValueError as exc:
                raise NsiError(f'Строка {line}: некорректная дата.') from exc
            if active and date_out:
                raise NsiError(f'Строка {line}: действующая запись содержит дату прекращения.')
            if active and normalized:
                if normalized in active_codes:
                    raise NsiError(f'Строка {line}: повтор действующего кода {normalized}.')
                active_codes.add(normalized)
            records.append(dict(external_id=external_id, code=code, normalized_code=normalized,
                                name=name, is_active=active, date_out=date_out))
    except (UnicodeError, csv.Error) as exc:
        raise NsiError('Некорректный CSV UTF-8.') from exc
    if not records or not active_codes:
        raise NsiError('Справочник пуст или не содержит доступных записей.')
    return Parsed(records, hashlib.sha256(raw).hexdigest(),
                  dict(total=len(records), selectable=len(active_codes),
                       inactive=sum(not r['is_active'] for r in records),
                       active_without_code=sum(r['is_active'] and not r['normalized_code'] for r in records)))
