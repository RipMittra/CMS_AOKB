import io
import unittest
import zipfile
from .services.parser import OID, NsiError, normalize_code, parse_source

HEADER = 'ID;S_CODE;NAME;REL;DATEOUT\n'
SAMPLE = HEADER + '1;А04.10.002;Исследование;1;\n2;A04.10.002;Старое;0;01.01.2018\n3;;Служебная;1;\n'

class ParserTests(unittest.TestCase):
    def parse(self, body=SAMPLE):
        return parse_source(body.encode('utf-8-sig'), 'source.csv', OID, '2.10')

    def test_normalization_and_stats(self):
        r = self.parse()
        self.assertEqual(r.stats, dict(total=3, selectable=1, inactive=1, active_without_code=1))
        self.assertEqual(r.rows[0]['code'], 'А04.10.002')
        self.assertEqual(r.rows[0]['normalized_code'], 'A04.10.002')
        self.assertEqual(normalize_code(' в01.001.001 '), 'B01.001.001')

    def test_invalid_records(self):
        for body in [HEADER, SAMPLE+'1;A01;Repeat;1;\n', SAMPLE+'4;A04.10.002;Repeat;1;\n',
                     HEADER+'1;A01;X;2;\n', HEADER+'1;A01;X;1;30.02.2020\n',
                     HEADER+'1;A01;X;1;\n4;A02;X;1;;extra\n', 'id;title\n1;test']:
            with self.subTest(body=body), self.assertRaises(NsiError):
                self.parse(body)

    def test_zip_and_plain_have_same_checksum(self):
        data = SAMPLE.encode('utf-8-sig')
        buf = io.BytesIO()
        with zipfile.ZipFile(buf,'w') as archive:
            archive.writestr(f'{OID}_2.10.csv', data)
        self.assertEqual(parse_source(buf.getvalue(), f'{OID}_2.10_csv.zip', OID, '2.10').checksum,
                         self.parse().checksum)

    def test_archive_rejects_bad_names_and_multiple_files(self):
        for names in [['../source.csv'], ['one.csv','two.csv'], ['source.json'], [f'{OID}_2.11.csv']]:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf,'w') as archive:
                for n in names: archive.writestr(n, SAMPLE)
            with self.assertRaises(NsiError):
                parse_source(buf.getvalue(), 'source.zip', OID, '2.10')

    def test_corrupt_zip(self):
        with self.assertRaises(NsiError):
            parse_source(b'not a zip', 'source.zip', OID, '2.10')

    def test_identity_conflict(self):
        with self.assertRaises(NsiError):
            parse_source(SAMPLE.encode(), f'{OID}_2.11.csv', OID, '2.10')
