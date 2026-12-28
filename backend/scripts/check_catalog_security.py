"""Isolated checks for access control and separation of catalogue editions."""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
from django.conf import settings
settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
settings.ALLOWED_HOSTS = ['testserver']
import django
django.setup()
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework.test import APIClient
from pages.models import CatalogEntry, CatalogEdition, CatalogState


call_command('migrate', verbosity=0, interactive=False)
draft = CatalogEdition.objects.create()
live = CatalogEdition.objects.create(published_at=timezone.now())
CatalogState.objects.update_or_create(pk=1, defaults={'draft':draft, 'live':live})
private = CatalogEntry.objects.create(edition=draft, ordinal=1, kind='legacy', title='PRIVATE')
public = CatalogEntry.objects.create(edition=live, ordinal=1, kind='legacy', title='Visible')
client = APIClient()
url = '/api/cms/service-catalog/'
assert client.get(url).status_code == 401
assert client.post(url, {}, format='json').status_code == 401
for params in ({}, {'q':'PRIVATE'}, {'taxonomy':'1'}, {'edition':draft.pk}):
    result = client.get('/api/public/service-catalog/', params)
    assert result.status_code == 200 and 'PRIVATE' not in str(result.data)
    assert 'origin' not in str(result.data) and 'nsi_id' not in str(result.data)
user = get_user_model().objects.create_user('catalog-editor')
user.groups.add(Group.objects.get_or_create(name='Editor')[0])
client.force_authenticate(user=user)
body = dict(action='assign', edition=draft.pk, revision=1, ids=[public.pk], category='Category', group='Group')
assert client.post(url, body, format='json').status_code == 403
user.groups.add(Group.objects.get_or_create(name='Administrator')[0])
assert client.post(url, body, format='json').status_code == 400
assert client.post(url, {**body,'revision':0}, format='json').status_code == 409
assert client.get(url).status_code == 200
from pages.models import CatalogCategory, CatalogGroup
category = CatalogCategory.objects.create(title='Shared')
group = CatalogGroup.objects.create(category=category,title='Original')
live.categories.add(category)
live.groups.add(group)
public.group=group
public.save()
# A draft must not be able to modify a group belonging only to the frozen edition.
assert client.post(url, {**body, 'ids':[private.pk], 'target':group.pk}, format='json').status_code == 400
for invalid in (
    dict(action='decide', view='compare', decision='excluded', ids=[public.pk]),
    dict(action='save_entry', key=public.pk, title='PRIVATE'),
    dict(action='save_entry', title='PRIVATE', target=group.pk),
    dict(action='decide', view='compare', decision='local', all=True, filters={}, count=1),
):
    response = client.post(url, dict(edition=draft.pk, revision=1, **invalid), format='json')
    assert response.status_code == 400, response.data
draft.categories.add(category)
draft.groups.add(group)
private.group=group
private.save()
response=client.post(url, dict(action='structure',edition=draft.pk,revision=1,node='group',
    key=group.pk,parent=category.pk,name='PRIVATE GROUP'),format='json')
assert response.status_code == 200, response.data
for params in ({'taxonomy':'1'},{'groups':str(group.pk)}, {'categories':str(category.pk)}):
    result=client.get('/api/public/service-catalog/',params)
    assert result.status_code==200 and 'PRIVATE' not in str(result.data) and 'Original' in str(result.data)
for direction in ('added','removed'):
    review=client.get(url,{'view':'groups','diff':direction})
    assert review.status_code==200 and len(review.data['changes']['items'])==1
    assert 'no-store' in review['Cache-Control']
csrf = APIClient(enforce_csrf_checks=True)
csrf.force_login(user)
assert csrf.post(url, body, format='json').status_code == 403
assert CatalogState.objects.get(pk=1).live_id == live.pk
public.refresh_from_db()
assert public.group_id == group.pk and public.group.title == 'Original'
# A fresh draft may reuse published identities, but cannot mutate the live tree
# or inherit unrelated decisions from a different source.
from nsi.models import NsiDictionary, NsiDictionaryVersion
from nsi.services.parser import OID
from pages.models import PriceImport, PriceImportRow

dictionary = NsiDictionary.objects.get_or_create(oid=OID, defaults={'name':'Test'})[0]
version = NsiDictionaryVersion.objects.create(dictionary=dictionary, version='9.99', checksum='a'*64)
def source(title, checksum):
    job = PriceImport.objects.create(source_type='excel', status='review', created_by=user,
                                     checksum=checksum*64, source_file='test.xlsx')
    PriceImportRow.objects.create(price_import=job, ordinal=1, title=title, amount=100,
                                  raw_group='Shared / Original', status='review')
    return job

def change(action, **kwargs):
    current = CatalogState.objects.get(pk=1).draft
    result = client.post(url, dict(action=action, edition=current.pk, revision=current.revision,
                                   **kwargs), format='json')
    assert result.status_code == 200, result.data
    return result.data

job = source('First', 'b')
change('compare', source=str(job.pk), source_revision=job.import_revision,
       version=version.pk, structure='empty')
assert change('distribute_missing', confirmed=True)['assigned'] == 1
assert change('distribute_all', confirmed=True)['assigned'] == 0
row = CatalogState.objects.get(pk=1).draft.entries.get()
assert row.group_id == group.pk
change('save_entry', key=row.pk, title='PRIVATE override', price='100', target=group.pk)
change('save_entry', title='PRIVATE standalone', price='50')
other = source('Second', 'c')
assert change('compare', source=str(other.pk), source_revision=other.import_revision,
              version=version.pk, structure='auto')['archived'] == 1
state = CatalogState.objects.get(pk=1)
assert set(state.draft.entries.values_list('title', flat=True)) == {'Second','PRIVATE standalone'}
assert state.draft.entries.get(title='Second').group_id == group.pk
assert state.live_id == live.pk and state.live.entries.get().title == 'Visible'
third = source('Third', 'd')
third.rows.update(code='UNKNOWN')
change('compare', source=str(third.pk), source_revision=third.import_revision,
       version=version.pk, structure='auto')
rows = CatalogState.objects.get(pk=1).draft.entries
unknown = rows.get(kind='missing')
change('decide', decision='local', view='compare', ids=[unknown.pk])
change('decide', decision='excluded', view='compare', ids=[rows.get(origin=None).pk])
assert change('distribute_missing', confirmed=True)['remaining'] == 0
assert rows.get(pk=unknown.pk).group_id == group.pk
change('publish', confirmed=True)
for query in ({'categories':str(category.pk)}, {'groups':str(group.pk)}):
    data = client.get('/api/public/service-catalog/', query).data
    assert data['count'] == 1 and data['items'][0]['title'] == 'Third'
assert live.entries.get().title == 'Visible'
print('Catalogue isolation and permissions OK')

