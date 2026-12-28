"""Interpret document headings without removing questionable rows from review."""
import re


class Headings:
    def __init__(self):
        self.category = self.group = ''

    def read(self, text):
        text = ' '.join(text.split()).strip(' |—_')
        if not text or len(text) > 300 or 'наименование услуги' in text.lower():
            return False
        for prefix, field in (('категория', 'category'), ('раздел', 'category'),
                              ('группа', 'group'), ('подраздел', 'group')):
            match = re.fullmatch(prefix + r'\s*[:—-]\s*(.+)', text, re.I)
            if match:
                if field == 'category':
                    self.group = ''
                setattr(self, field, match[1])
                return True
        match = re.search(r'(?<![а-я])((?:не)?медицинские услуги)$', text, re.I)
        if match or text.lower().startswith(('осп ', 'областной перинатальный центр', 'лечебно-диагностический центр')):
            self.category = match[1].capitalize() if match else text
            self.group = ''
        elif text[:6].isupper() and len(text) >= 5:
            if self.category:
                self.group = text
            else:
                self.category = text
        else:
            return False
        return True

    def path(self):
        return ' / '.join(filter(None, (self.category, self.group)))


def pdf_paths(rows):
    headings = Headings()
    for row in rows:
        if not row['source_row'] and not row['raw_amount'].strip() and not row['raw_code'].strip():
            if headings.read(row['raw_title']):
                yield ''
                continue
        yield headings.path()
