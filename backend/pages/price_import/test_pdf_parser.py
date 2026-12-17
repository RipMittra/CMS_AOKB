"""Autonomous tests: no database or OCR executable required."""
import io
import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw
from . import pdf_parser as pdf
from .parser import ImportError


def sample_pdf():
    """Minimal single-page PDF with a four-column ruled table and text layer."""
    content = ['0.8 w']
    for x in (50,80,150,480,550):
        content.append(f'{x} 680 m {x} 740 l S')
    for y in (680,710,740):
        content.append(f'50 {y} m 550 {y} l S')
    for y,n,code,title,price in ((721,'1','A04.10.002','Echo','1900.50'),(691,'2','A05.10.006','ECG','800.00')):
        for x,t in ((56,n),(84,code),(154,title),(484,price)):
            content.append(f'BT /F1 9 Tf {x} {y} Td ({t}) Tj ET')
    stream='\n'.join(content).encode()
    objects=[
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 840] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        f'<< /Length {len(stream)} >>\nstream\n'.encode()+stream+b'\nendstream',
    ]
    out=bytearray(b'%PDF-1.4\n')
    offsets=[0]
    for i,body in enumerate(objects,1):
        offsets.append(len(out));out.extend(f'{i} 0 obj\n'.encode()+body+b'\nendobj\n')
    xref=len(out)
    out.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode())
    for offset in offsets[1:]:out.extend(f'{offset:010d} 00000 n \n'.encode())
    out.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    return bytes(out)


class PdfParserTests(unittest.TestCase):
    def test_text_pdf(self):
        with patch.object(pdf,'ocr_words',side_effect=AssertionError('OCR should not run')):
            kind,rows,pages=pdf.parse_pdf(sample_pdf())
        self.assertEqual(kind,'pdf')
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['raw_code'],'A04.10.002')
        self.assertEqual(str(rows[0]['amount']),'1900.50')
        self.assertEqual(rows[1]['ordinal'],2)
        self.assertFalse(pages[0]['reviewed'])
        self.assertEqual(rows[0]['source_page'],1)
        self.assertTrue(all(0<=p<=1 for p in rows[0]['source_bbox']))

    def test_preview(self):
        preview=pdf.page_png(sample_pdf(),1)
        with Image.open(io.BytesIO(preview)) as img:
            self.assertEqual(img.format,'PNG')
        _,rows,_=pdf.parse_pdf(sample_pdf())
        fragment=pdf.page_png(sample_pdf(),1,rows[0]['source_bbox'])
        with Image.open(io.BytesIO(fragment)) as img:
            self.assertLess(img.height,img.width)
        with self.assertRaises(ImportError): pdf.page_png(sample_pdf(),2)
        with self.assertRaises(ImportError): pdf.page_png(sample_pdf(),1,[1,0,0,1])

    def test_invalid_pdf(self):
        for raw in (b'',b'not pdf',b'%PDF-invalid'):
            with self.assertRaises(ImportError): pdf.open_pdf(raw)

    def test_scan_coordinates_and_unverified_values(self):
        image=Image.new('RGB',(2500,3500),'white')
        draw=ImageDraw.Draw(image)
        for x in (210,325,630,2010,2300):draw.line((x,300,x,400),fill='black',width=4)
        for y in (300,350,400):draw.line((210,y,2300,y),fill='black',width=4)
        buf=io.BytesIO();image.save(buf,format='PDF',resolution=300)
        words=[(260,325,'1'),(450,325,'A04.10.002'),(1000,325,'Echo'),(2150,325,'45009'),
               (260,375,'2'),(1000,375,'ECG'),(2150,375,'8OO')]
        with patch.object(pdf,'ocr_words',return_value=words):
            kind,rows,pages=pdf.parse_pdf(buf.getvalue())
        self.assertEqual(kind,'scanned_pdf')
        self.assertEqual(len(rows),2)
        self.assertEqual(str(rows[0]['amount']),'45009.00')
        self.assertIsNone(rows[1]['amount'])
        self.assertIn(pdf.OCR_FLAG,rows[0]['flags'])
        self.assertFalse(pages[0]['reviewed'])

    def test_unsupported_layout_keeps_page_for_manual_review(self):
        buf=io.BytesIO()
        Image.new('RGB',(500,700),'white').save(buf,format='PDF')
        kind,rows,pages=pdf.parse_pdf(buf.getvalue())
        self.assertEqual(kind,'scanned_pdf')
        self.assertEqual(rows,[])
        self.assertEqual(pages,[{'page':1,'status':'layout_unrecognized','rows':0,'reviewed':False}])

    def test_cell_words_preserve_multiline_title(self):
        cells=pdf.cell_words([(30,20,'second'),(20,6,'first'),(60,6,'word')],[0,10,15,80,100],[0,40])
        self.assertEqual(cells[0,2],'first word second')
