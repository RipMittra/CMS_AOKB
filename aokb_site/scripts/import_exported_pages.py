"""Reconcile this explicitly supplied export batch; never publish or overwrite variants."""
import os, sys, json, uuid, hashlib, re
from pathlib import Path
from datetime import datetime, timezone
backend=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(backend))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.db import transaction,connection
from django.contrib.auth import get_user_model
from pages.models import Page,PagePublication,SiteConfiguration
from pages.cms_service import canonical_fields,write_draft,lock_site
from pages.page_document import normalize_document

root=backend.parents[1]
batch=root/'Json_pages'/'перенос_2026-11-23'
names=['центры.json','услуги.json','о-больнице.json','контакты.json']
apply='--apply' in sys.argv
def canonical(value): return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def sha(value): return hashlib.sha256(canonical(value).encode()).hexdigest()
def server_data(p):
    return {'title':p.title,'slug':p.slug,'parent':p.parent_id,'seo_title':p.seo_title,
            'seo_description':p.seo_description,'content':normalize_document(p.content)}
def media_in(value):
    found=[]
    def visit(node):
        if isinstance(node,dict):
            for k,v in node.items():
                if k.lower() in ('src','mediaurl','image','imageurl','imgsrc','url') and isinstance(v,str) and v:
                    if v.startswith('data:'): found.append({'type':'embedded','length':len(v)})
                    elif v.startswith('/media/'):
                        from django.conf import settings
                        found.append({'type':'local-media','url':v,'exists':(Path(settings.MEDIA_ROOT)/v[len('/media/'):]).is_file()})
                    elif re.match(r'https?://',v): found.append({'type':'external','url':v})
                visit(v)
        elif isinstance(node,list):
            for item in node: visit(item)
    visit(value)
    return found

report={'timestamp_utc':datetime.now(timezone.utc).isoformat(),'mode':'apply' if apply else 'read_only_plan',
    'excluded_files':['главная(1).json'],'pages':[]}
with transaction.atomic():
    if not apply:
        with connection.cursor() as c: c.execute('SET TRANSACTION READ ONLY')
    admins=list(get_user_model().objects.filter(is_active=True,groups__name='Administrator').distinct())
    if len(admins)!=1: raise RuntimeError('Need one unambiguous existing CMS Administrator for this import.')
    actor=admins[0]
    if apply: lock_site(actor)
    before=list(Page.objects.order_by('pk'))
    before_rows=list(Page.objects.order_by('pk').values())
    before_home=SiteConfiguration.objects.get(pk=1).home_page_id
    before_documents={p.pk:server_data(p) for p in before}
    publication_before=list(PagePublication.objects.order_by('pk').values())
    report['before_count']=len(before)
    report['publications_before']=len(publication_before)
    for name in names:
        raw=(batch/name).read_bytes()
        doc=json.loads(raw.decode('utf-8-sig'))
        data=canonical_fields({'title':doc['title'],'slug':doc.get('slug') or doc['id'],
            'parent':doc.get('parent'),'seo_title':doc.get('seoTitle',''),'seo_description':doc.get('seoDescription',''),
            'content':normalize_document(doc)})
        if data['parent'] is not None: raise RuntimeError('Unexpected parent in this flat import batch.')
        entry={'file':name,'source_id':doc['id'],'title':data['title'],'requested_slug':data['slug'],
               'file_sha256':hashlib.sha256(raw).hexdigest(),'document_sha256':sha(data['content']),
               'block_ids':[b['id'] for b in data['content']['blocks']],'block_types':[b['type'] for b in data['content']['blocks']],
               'resources':media_in(data['content'])}
        original_fingerprint=sha(data)
        client_id=uuid.uuid5(uuid.NAMESPACE_URL,'aokb-export:'+str(doc['id'])+':'+original_fingerprint)
        existing=Page.objects.filter(client_id=client_id).first()
        same=next((p for p in Page.objects.filter(parent_id=data['parent'],slug=data['slug']) if server_data(p)==data),None)
        if existing or same:
            target=existing or same
            entry.update(action='already_present',server_id=target.pk,slug=target.slug,
                current_matches_export=server_data(target)==data)
        else:
            occupied=Page.objects.filter(parent_id=data['parent'],slug=data['slug']).first()
            if occupied:
                raise RuntimeError('Address occupied by a different document; refusing overwrite or extra variant: '+data['slug'])
            entry.update(action='create',slug=data['slug'])
            if apply:
                payload={'operation_id':str(uuid.uuid5(client_id,'create')),'client_id':str(client_id),**data}
                result,status,replay=write_draft(actor,payload)
                created=Page.objects.get(pk=result['id'])
                if server_data(created)!=data: raise RuntimeError('Read-back verification mismatch')
                entry.update(server_id=created.pk,revision=created.draft_revision,verified=True)
        report['pages'].append(entry)
    # Existing documents and all public snapshots must remain unchanged.
    for p in before:
        if server_data(Page.objects.get(pk=p.pk))!=before_documents[p.pk]: raise RuntimeError('Preexisting page changed')
    if list(Page.objects.filter(pk__in=[p.pk for p in before]).order_by('pk').values())!=before_rows:
        raise RuntimeError('Preexisting page metadata changed')
    if SiteConfiguration.objects.get(pk=1).home_page_id!=before_home: raise RuntimeError('Homepage assignment changed')
    if list(PagePublication.objects.order_by('pk').values())!=publication_before: raise RuntimeError('Publication changed')
    report['after_count']=Page.objects.count()
    report['publications_after']=PagePublication.objects.count()
    report['existing_pages_unchanged']=True
    report['homepage_assignment_unchanged']=True
report['success']=True
output=batch/('import-four-result.json' if apply else 'import-four-plan.json')
output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))
