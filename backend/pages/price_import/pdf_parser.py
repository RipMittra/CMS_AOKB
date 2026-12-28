"""Conservative extraction for ruled, four-column AOKB tables.

Coordinates are normalized (left, top, right, bottom) on the rendered page.
No OCR result is authoritative. Unsupported layouts become manual-review pages.
"""
import csv
import io
import os
import re
import subprocess
from collections import defaultdict

from .parser import ImportError, MAX_FILE, MAX_ROWS, amount

MAX_PAGES = 80
MAX_PIXELS = 12_000_000
DPI = 300
PDF_KINDS = ('pdf', 'scanned_pdf')
OCR_FLAG = 'OCR: сверить каждое поле с оригиналом'
PDF_FLAG = 'PDF: сверить каждое поле с оригиналом'


def open_pdf(raw):
    if not raw or len(raw)>MAX_FILE or not raw.startswith(b'%PDF-'):
        raise ImportError('Некорректный PDF или размер больше 20 МиБ.')
    import pypdfium2 as pdfium
    try:
        doc=pdfium.PdfDocument(raw)
    except Exception as exc:
        raise ImportError('Не удалось открыть PDF (возможно, защищён паролем).') from exc
    if not 1<=len(doc)<=MAX_PAGES:
        doc.close()
        raise ImportError('PDF должен содержать от 1 до 80 страниц.')
    return doc


def render(page, dpi=DPI):
    w,h=page.get_size()
    scale=dpi/72
    if min(w,h)<=0 or w*scale*h*scale>MAX_PIXELS or max(w,h)*scale>6000:
        raise ImportError('Размер страницы PDF превышает допустимый.')
    bitmap=page.render(scale=scale)
    try:
        return bitmap.to_pil().convert('RGB').copy()
    finally:
        bitmap.close()


def page_png(raw, number, bbox=None):
    doc=open_pdf(raw)
    try:
        if not 1<=number<=len(doc): raise ImportError('Страница не найдена.')
        page=doc[number-1]
        try:
            image=render(page,DPI if bbox else 144)
            if bbox:
                if (not isinstance(bbox,list) or len(bbox)!=4 or
                    not all(isinstance(v,(int,float)) and 0<=v<=1 for v in bbox) or
                    bbox[0]>=bbox[2] or bbox[1]>=bbox[3]):
                    raise ImportError('Некорректные координаты строки.')
                w,h=image.size
                image=image.crop((max(0,int(bbox[0]*w)-12),max(0,int(bbox[1]*h)-12),
                    min(w,int(bbox[2]*w)+12),min(h,int(bbox[3]*h)+12)))
            buf=io.BytesIO()
            image.save(buf,format='PNG')
            return buf.getvalue()
        finally: page.close()
    finally: doc.close()


def clusters(values, gap):
    groups=[]
    for v in values:
        if groups and v-groups[-1][-1]<=gap: groups[-1].append(v)
        else: groups.append([v])
    return [int(sum(g)/len(g)) for g in groups]


def grid(image):
    import cv2
    import numpy as np
    gray=cv2.cvtColor(np.array(image),cv2.COLOR_RGB2GRAY)
    h,w=gray.shape
    binary=cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY_INV,31,15)
    horizontal=cv2.morphologyEx(binary,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(max(30,w//8),1)))
    vertical=cv2.morphologyEx(binary,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(1,max(20,h//55))))
    # Detect long horizontal rules, with modest tolerance for scan skew.
    ys=clusters(np.flatnonzero((horizontal>0).sum(axis=1)>w*.28).tolist(),max(3,h//250))
    if len(ys)<2: return None
    top,bottom=ys[0],ys[-1]
    if bottom-top<20: return None
    # Merged section headings and slightly skewed scans can weaken vertical rules.
    # Try a lower threshold only when the stricter geometry fails.
    xs=None
    for fraction in (.34,.25):
        candidates=clusters(np.flatnonzero((vertical[top:bottom]>0).sum(axis=0)>(bottom-top)*fraction).tolist(),max(4,w//160))
        if len(candidates)==5 and (candidates[1]-candidates[0]<w*.12 and candidates[2]-candidates[1]<w*.26
            and candidates[3]-candidates[2]>w*.25 and candidates[4]-candidates[3]<w*.25):
            xs=candidates
            break
    if xs is None: return None
    # Remove rules before OCR, but do not modify the source document.
    mask=cv2.bitwise_or(horizontal,vertical)
    clean=gray.copy()
    clean[mask>0]=255
    from PIL import Image
    return xs,ys,Image.fromarray(clean)


def ocr_words(image):
    buf=io.BytesIO()
    image.save(buf,format='PNG')
    try:
        proc=subprocess.run(['tesseract','stdin','stdout','-l','rus+eng','--psm','6','tsv'],
            input=buf.getvalue(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=True,
            env={**os.environ,'OMP_THREAD_LIMIT':'2'})
    except (OSError,subprocess.SubprocessError) as exc:
        raise ImportError('OCR недоступен или превышено время обработки страницы.') from exc
    result=[]
    for row in csv.DictReader(io.StringIO(proc.stdout.decode('utf-8')),delimiter='\t',quoting=csv.QUOTE_NONE):
        t=(row.get('text') or '').strip()
        if not t: continue
        try:
            x,y,w,h=[int(row[k]) for k in ('left','top','width','height')]
            if float(row['conf'])<0: continue
        except (ValueError,TypeError,KeyError): continue
        result.append((x+w/2,y+h/2,t))
    return result


def cell_words(words,xs,ys):
    import bisect
    cells=defaultdict(list)
    for x,y,t in words:
        i=bisect.bisect_right(ys,y)-1
        j=bisect.bisect_right(xs,x)-1
        if 0<=i<len(ys)-1 and 0<=j<4:
            cells[i,j].append((y,x,t))
    # Group words by baseline; retain multi-line cell content in reading order.
    result={}
    for key,values in cells.items():
        lines=[]
        for y,x,t in sorted(values):
            if not lines or abs(y-lines[-1][0])>12: lines.append((y,[]))
            lines[-1][1].append((x,t))
        result[key]=' '.join(' '.join(t for _,t in sorted(line)) for _,line in lines)
    return result


def extract_page(page,number):
    image=render(page)
    g=grid(image)
    textpage=page.get_textpage()
    try:
        text_layer=bool(textpage.get_text_range().strip())
        if g is None: return [], 'layout_unrecognized', not text_layer
        xs,ys,clean=g
        w,h=image.size
        if text_layer:
            pw,ph=page.get_size()
            # PDFium bounded text uses PDF bottom-left coordinates.
            cells={}
            for i,(y0,y1) in enumerate(zip(ys,ys[1:])):
                for j,(x0,x1) in enumerate(zip(xs,xs[1:])):
                    cells[i,j]=' '.join(textpage.get_text_bounded(
                        left=x0/w*pw,bottom=(1-y1/h)*ph,right=x1/w*pw,top=(1-y0/h)*ph
                    ).split())
        else:
            try:
                cells=cell_words(ocr_words(clean),xs,ys)
            except ImportError as exc:
                return [],str(exc),True
    finally: textpage.close()
    rows=[]
    for i,(y0,y1) in enumerate(zip(ys,ys[1:])):
        num,code,title,raw_price=[cells.get((i,j),'').strip() for j in range(4)]
        if not any((num,code,title,raw_price)): continue
        # Keep suspicious rows as candidates (even with absent price).
        # Headers/merged cells may also appear: reviewer explicitly excludes them.
        flags=[PDF_FLAG if text_layer else OCR_FLAG]
        if not num.isascii() or not num.isdecimal(): flags.append('Проверьте номер / границы строки')
        if not title or len(title)>500: flags.append('Проверьте название')
        if len(code)>100: flags.append('Проверьте код')
        try: price=amount(raw_price)
        except ImportError: price=None;flags.append('Проверьте цену')
        rows.append(dict(source_sheet='',source_row=int(num) if num.isascii() and num.isdecimal() and len(num)<=9 and int(num)>0 else None,
            source_page=number,source_bbox=[xs[0]/w,y0/h,xs[-1]/w,y1/h],
            raw_code=code,raw_title=title,raw_amount=raw_price,raw_unit='',raw_group='',
            code=code if len(code)<=100 else '',title=title if len(title)<=500 else '',amount=price,unit='',flags=flags))
    return rows, ('extracted' if rows else 'no_rows'), not text_layer


def parse_pdf(raw, progress=lambda *_:None):
    doc=open_pdf(raw)
    rows=[]; pages=[]; scanned=False
    try:
        for index in range(len(doc)):
            page=doc[index]
            try:
                extracted,status,ocr=extract_page(page,index+1)
            except ImportError as exc:
                extracted,status,ocr=[],str(exc),False
            finally: page.close()
            scanned=scanned or ocr
            pages.append(dict(page=index+1,status=status,rows=len(extracted),reviewed=False))
            rows.extend(extracted)
            if len(rows)>MAX_ROWS: raise ImportError('Превышено допустимое число строк PDF.')
            progress(index+1,len(doc))
    finally: doc.close()
    from .headings import pdf_paths
    for i,(row,path) in enumerate(zip(rows,pdf_paths(rows)),1):
        row['ordinal']=i
        row['raw_group']=path
    return ('scanned_pdf' if scanned else 'pdf'),rows,pages
