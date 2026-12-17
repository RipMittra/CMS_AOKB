import io
import unittest
from decimal import Decimal
from .parser import parse, amount, ImportError

class ParserTests(unittest.TestCase):
    def test_exact_amounts(self):
        for raw, expected in [('45 000,00','45000.00'),('850,50','850.50'),('1900','1900.00'),('45009','45009.00'),('1 500 руб.','1500.00')]:
            self.assertEqual(amount(raw), Decimal(expected))

    def test_invalid_amounts(self):
        for raw in ('-1','1.001','1e3','1 50','', 'NaN','10000000000','=1000+5'):
            with self.subTest(raw=raw), self.assertRaises(ImportError): amount(raw)

    def test_csv_rows_and_flags(self):
        data='Код услуги;Наименование;Цена;Стр. PDF\nA04.10.002;Исследование;1900;1\n;Не определено;?;2\n'
        kind, rows=parse(data.encode(),'test.csv')
        self.assertEqual(kind,'csv');self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['source_page'],1)
        self.assertEqual(rows[0]['amount'],Decimal('1900.00'))
        self.assertIsNone(rows[1]['amount'])
        self.assertIn('Проверьте цену',rows[1]['flags'])

    def test_missing_header(self):
        with self.assertRaises(ImportError):parse('Код;Название\n1;Тест\n'.encode(),'test.csv')

    def test_duplicate_header(self):
        with self.assertRaises(ImportError):parse('Название;Цена;Стоимость\nТест;10;20\n'.encode(),'test.csv')

    def test_xlsx_formula_is_not_trusted(self):
        from openpyxl import Workbook
        wb=Workbook();wb.active.title='Прейскурант'
        wb.active.append(['Наименование услуги','Цена, руб.'])
        wb.active.append(['Тест','=2+2'])
        buf=io.BytesIO();wb.save(buf)
        _, rows=parse(buf.getvalue(),'test.xlsx')
        self.assertIsNone(rows[0]['amount'])
        self.assertEqual(rows[0]['raw_amount'],'=2+2')

    def test_invalid_xlsx_and_pdf(self):
        for name in ('test.xlsx','test.pdf'):
            with self.assertRaises(ImportError):parse(b'bad',name)
