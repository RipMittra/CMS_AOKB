"""Disposable PostgreSQL-backed browser QA, never the working database."""
import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
from datetime import datetime, timezone as utc_timezone
from django.conf import settings
settings.DATABASES['default']['TEST'] = {'NAME':'test_cms_browser_'+datetime.now(utc_timezone.utc).strftime('%Y%m%d_%H%M%S')}
django.setup()
from django.test.utils import setup_test_environment, setup_databases, teardown_databases
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
setup_test_environment()
old = setup_databases(verbosity=0,interactive=False)
try:
    account = get_user_model().objects.create_user(username='cms-qa',password='qa-only-local-2026')
    account.groups.add(Group.objects.get(name='Administrator'))
    from pages.models import Page, PagePublication, MedicalCenter, MedicalDepartment
    center = MedicalCenter.objects.create(title='Проверочный центр CMS',slug='qa-center',summary='Согласованные сведения центра')
    department = MedicalDepartment.objects.create(title='Проверочное отделение CMS',slug='qa-department',center=center,hours='Круглосуточно')
    from django.utils import timezone
    paths = ['/', '/patients/guide/', '/services/', '/centers/', '/contacts/']
    for i,path in enumerate(paths):
        page = Page.objects.create(title=f'DRAFT_ONLY_TITLE_{i}',slug=f'ssr-fixture-{i}',created_by=account,
            content={'schemaVersion':2,'blocks':[{'id':f'text-{i}','type':'text','name':'Text','data':{'description':f'DRAFT_ONLY_BODY_{i}'},'style':{},'responsive':{}}]},draft_revision=2,
            seo_title=f'DRAFT_ONLY_SEO_{i}')
        if path == '/centers/':
            page.title = 'Проверка центров CMS'
            page.content = {'schemaVersion':2,'blocks':[dict(id='qa-catalog',type='catalog',name='Центры и отделения',data=dict(title='Центры',descriptionLabel='Описание',collectionLabel='Отделения',preset='centers'),style={},responsive={},children=[dict(id='qa-center',type='catalogEntry',name='Центр',data=dict(title=center.title,unitSummary=center.summary,directoryId=str(center.pk),directoryRevision=1),style={},responsive={},children=[dict(id='qa-department',type='catalogDetail',name='Отделение',data=dict(title=department.title,unitSummary='',unitHours=department.hours,directoryId=str(department.pk),directoryRevision=1),style={},responsive={},children=[])])])]}
            page.save(update_fields=['title','content'])
        PagePublication.objects.create(page=page,title=f'PUBLIC_TITLE_{i}',path=path,
            content={'schemaVersion':2,'blocks':[{'id':f'text-{i}','type':'text','name':'Text','data':{'description':f'PUBLIC_BODY_{i}'},'style':{},'responsive':{}}]},
            seo_title=f'PUBLIC_SEO_{i}',seo_description=f'PUBLIC_DESCRIPTION_{i}',source_revision=1,published_at=timezone.now(),published_by=account)
    print('Disposable CMS QA server ready; all rows belong to the test database.',flush=True)
    call_command('runserver','127.0.0.1:8008',use_reloader=False)
finally:
    teardown_databases(old,verbosity=0)
