"""Read official HTML only; never execute page scripts or import database data."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests, json, hashlib, csv, re

ROOT=Path(__file__).parent/'aokb-transfer'
ROOT.mkdir(exist_ok=True)
class Node:
    def __init__(self,tag='',attrs=(),parent=None):
        self.tag=tag;self.attrs=dict(attrs);self.children=[];self.parent=parent
    def walk(self):
        yield self
        for c in self.children:
            if isinstance(c,Node): yield from c.walk()
    def text(self):
        if self.tag in ('script','style','nav','footer'):return ''
        return ' '.join(c.text() if isinstance(c,Node) else c for c in self.children).strip()
class Tree(HTMLParser):
    def __init__(self,raw):
        super().__init__(convert_charrefs=True);self.root=Node();self.current=self.root;self.feed(raw)
    def handle_starttag(self,tag,attrs):
        n=Node(tag,attrs,self.current);self.current.children.append(n)
        if tag not in ('img','br','hr','input','meta','link','source','wbr','area','embed'):self.current=n
    def handle_endtag(self,tag):
        n=self.current
        while n.parent:
            if n.tag==tag:self.current=n.parent;return
            n=n.parent
    def handle_data(self,data):self.current.children.append(data)

def canonical(url):
    p=urlsplit(urljoin('https://aokb28.su',url))
    return urlunsplit(('https',p.netloc.lower().removeprefix('www.'),re.sub('/+','/',p.path),'',''))
def fetch(url):
    name=hashlib.sha256(url.encode()).hexdigest()[:20]+'.html'
    file=ROOT/name
    try:
        if not file.exists():
            r=requests.get(url,timeout=(8,35));r.raise_for_status();r.encoding=r.apparent_encoding
            file.write_text(r.text,encoding='utf-8')
        tree=Tree(file.read_text(encoding='utf-8')).root
        main=next((n for n in tree.walk() if 'page-temp' in n.attrs.get('class','').split()),None)
        if main is None:return dict(url=url,status='content_container_missing')
        for n in list(main.walk()):
            if 'bx-breadcrumb' in n.attrs.get('class',''):n.children=[]
        title=next((n.text() for n in main.walk() if n.tag=='h1' and n.text()),'')
        links=[];images=[]
        for n in main.walk():
            attr='href' if n.tag=='a' else 'src' if n.tag=='img' else None
            if not attr or not n.attrs.get(attr):continue
            target=urljoin(url,n.attrs[attr])
            if urlsplit(target).scheme not in ('http','https','tel','mailto'):continue
            if n.tag=='img':images.append(dict(url=target,alt=n.attrs.get('alt','')))
            elif n.text():links.append(dict(url=target,title=n.text()))
        paragraphs=[]
        for n in main.walk():
            if n.tag in ('p','h2','h3','h4','li') and n.text() and not any(c.tag in ('p','h2','h3','h4','li') for c in n.walk() if c is not n):
                paragraphs.append(n.text())
        content='\n\n'.join(dict.fromkeys(paragraphs)) or main.text()
        return dict(url=url,title=title,text=content,links=links,images=images,status='extracted_pending_review',snapshot=name)
    except Exception as e:return dict(url=url,status='unavailable',error=type(e).__name__)

roots=['https://aokb28.su/hospital/centers/','https://aokb28.su/hospital/']
index=[]
for url in roots:
    r=requests.get(url,timeout=35);r.raise_for_status();r.encoding=r.apparent_encoding
    tree=Tree(r.text).root
    for n in tree.walk():
        if n.tag!='a' or not n.attrs.get('href'):continue
        target=canonical(n.attrs['href']);path=urlsplit(target).path
        if urlsplit(target).netloc!='aokb28.su':continue
        if path.startswith(('/hospital/centers/','/hospital/stationar/','/hospital/regional/','/hospital/str-podr/')) and n.text():
            if not any(x['url']==target for x in index):index.append(dict(url=target,label=n.text()))
urls=list(dict.fromkeys(roots+[x['url'] for x in index]+['https://aokb28.su/hospital/price-list/index.php?ID=3098','https://aokb28.su/documents/norm-baza/','https://aokb28.su/hospital-patient/useful-information/podgotovka-k-diagnosticheskim-issledovaniyam-/']))
with ThreadPoolExecutor(max_workers=4) as pool:records=list(pool.map(fetch,urls))
for row in records:
    row['label']=next((x['label'] for x in index if x['url']==row['url']),row.get('title',''))
(ROOT/'sources.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
with (ROOT/'source_inventory.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=['url','label','status','snapshot']);writer.writeheader()
    writer.writerows({k:r.get(k,'') for k in writer.fieldnames} for r in records)
print(json.dumps(dict(sources=len(records),extracted=sum(r['status']=='extracted_pending_review' for r in records),unavailable=[r['url'] for r in records if r['status']!='extracted_pending_review']),ensure_ascii=True))
