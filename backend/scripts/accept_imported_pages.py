"""Publish the four selected imports after exact verification; preserve all other data."""
import os,sys,json,hashlib,uuid,copy
from datetime import datetime,timezone
from pathlib import Path
backend=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(backend))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.conf import settings
from django.db import transaction
from django.contrib.auth import get_user_model
from pages.models import Page,PagePublication,SiteConfiguration
from pages.cms_service import canonical_fields,change_publication,resolve_public_page,lock_site,write_draft,CmsError
from pages.page_document import normalize_document

if settings.DATABASES['default']['NAME']!='Website_BD': raise RuntimeError('Expected Website_BD')
batch=backend.parents[1]/'Json_pages'/'перенос_2026-11-23'
manifest=json.loads((batch/'import-four-result.json').read_text(encoding='utf-8'))
if len(manifest['pages'])!=4 or {p['slug'] for p in manifest['pages']}!={'centers','services','about','contacts'}:
    raise RuntimeError('Unexpected import selection')
report={'timestamp_utc':datetime.now(timezone.utc).isoformat(),'pages':[]}
with transaction.atomic():
    actors=list(get_user_model().objects.filter(is_active=True,groups__name='Administrator').distinct())
    if len(actors)!=1: raise RuntimeError('CMS actor ambiguous')
    actor=actors[0]
    lock_site(actor)
    ids=[item['server_id'] for item in manifest['pages']]
    all_pages=list(Page.objects.order_by('pk').values())
    untouched_publications=list(PagePublication.objects.exclude(page_id__in=ids).order_by('pk').values())
    site_before=SiteConfiguration.objects.get(pk=1)
    home_before=site_before.home_page_id
    structure_before=site_before.structure_version
    if home_before in ids: raise RuntimeError('Selected imports unexpectedly include homepage')
    verified=[]
    for item in manifest['pages']:
        raw=(batch/item['file']).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=item['file_sha256']: raise RuntimeError('Source export changed')
        doc=json.loads(raw.decode('utf-8-sig'))
        expected=canonical_fields({'title':doc['title'],'slug':doc['slug'],'parent':doc.get('parent'),
            'seo_title':doc.get('seoTitle',''),'seo_description':doc.get('seoDescription',''),'content':normalize_document(doc)})
        page=Page.objects.select_for_update().get(pk=item['server_id'])
        actual={'title':page.title,'slug':page.slug,'parent':page.parent_id,'seo_title':page.seo_title,
            'seo_description':page.seo_description,'content':normalize_document(page.content)}
        if actual!=expected: raise RuntimeError('Server draft differs from selected export: '+item['slug'])
        verified.append((item,page,expected))
    for item,page,expected in verified:
        existing=PagePublication.objects.filter(page=page).first()
        path='/'+page.slug+'/'
        same=existing and existing.is_active and all([
            existing.path==path,existing.title==page.title,existing.content==expected['content'],
            existing.seo_title==page.seo_title,existing.seo_description==page.seo_description,
            existing.source_revision==page.draft_revision])
        if same:
            action='already_published'
        else:
            version=existing.publication_version if existing else 0
            operation_id=str(uuid.uuid5(uuid.NAMESPACE_URL,f"aokb-import-accept:{page.client_id}:{page.draft_revision}:{version}"))
            change_publication(actor,page.pk,{'operation_id':operation_id,'expected_revision':page.draft_revision,
                'expected_publication_version':version})
            _,replayed=change_publication(actor,page.pk,{'operation_id':operation_id,'expected_revision':page.draft_revision,
                'expected_publication_version':version})
            if not replayed: raise RuntimeError('Publication replay not detected')
            if PagePublication.objects.get(page=page).publication_version!=version+1: raise RuntimeError('Publication version incremented twice')
            action='published'
        public=resolve_public_page(path)
        if public['content']!=expected['content'] or public['title']!=expected['title']: raise RuntimeError('Public read mismatch')
        # Exercise a later draft change in an inner transaction, and roll it back.
        with transaction.atomic():
            changed=copy.deepcopy(expected['content'])
            changed['blocks']=[]
            updated,_,_=write_draft(actor,{'operation_id':str(uuid.uuid4()),'expected_revision':page.draft_revision,
                'changes':{'title':'ACCEPTANCE_DRAFT_ONLY','content':changed}},page.pk)
            if updated['draft_revision']!=page.draft_revision+1: raise RuntimeError('Draft revision did not increment')
            if resolve_public_page(path)!=public: raise RuntimeError('Draft leaked into public snapshot')
            try:
                write_draft(actor,{'operation_id':str(uuid.uuid4()),'expected_revision':page.draft_revision,
                    'changes':{'title':'STALE_ACCEPTANCE_CHANGE'}},page.pk)
            except CmsError as error:
                if error.code!='revision_conflict': raise
            else: raise RuntimeError('Stale draft revision was accepted')
            transaction.set_rollback(True)
        report['pages'].append({'id':page.pk,'title':page.title,'path':path,'action':action,
            'revision':page.draft_revision,'publication_version':public['publication_version'],
            'content':public['content'],'draft_isolation_verified':True})
    if list(Page.objects.order_by('pk').values())!=all_pages: raise RuntimeError('A draft changed')
    if list(PagePublication.objects.exclude(page_id__in=ids).order_by('pk').values())!=untouched_publications: raise RuntimeError('Unselected publication changed')
    site_after=SiteConfiguration.objects.get(pk=1)
    if site_after.home_page_id!=home_before or site_after.structure_version!=structure_before: raise RuntimeError('Site configuration changed')
    report.update(page_count=Page.objects.count(),publication_count=PagePublication.objects.count(),
        homepage_unchanged=True,all_drafts_unchanged=True,unselected_publications_unchanged=True)
report['success']=True
out=backend.parent/'отчёты'/'IMPORTED_PAGES_ACCEPTANCE_2026-11-23.json'
out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({**report,'pages':[{k:v for k,v in p.items() if k!='content'} for p in report['pages']]},ensure_ascii=True,indent=2))
