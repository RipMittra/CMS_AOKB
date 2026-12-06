"""Real PostgreSQL checks; all test rows are rolled back."""
import uuid
from datetime import datetime, timezone
from django.db import transaction, IntegrityError
from django.db.models.deletion import ProtectedError
from django.contrib.auth import get_user_model
from django.test import RequestFactory
from django.http import HttpResponse
from pages.models import Page, PagePublication, PagePlacementGrant, SiteConfiguration, CmsOperation
from pages.middleware import CmsSchemaMaintenance


def verify_constraints():
    passed = []
    def rejects(name, fn):
        try:
            with transaction.atomic():
                fn()
        except IntegrityError:
            passed.append(name)
        else:
            raise AssertionError('Constraint not enforced: ' + name)

    with transaction.atomic():
        user = get_user_model().objects.create(username='schema_fixture_' + uuid.uuid4().hex)
        a = Page.objects.create(title='A', slug='test-a')
        b = Page.objects.create(title='B', slug='test-b')
        Page.objects.create(title='Child', slug='child', parent=a)
        Page.objects.create(title='Other child', slug='child', parent=b)
        passed.append('same slug under different parents')
        assert a.content == {'schemaVersion': 2, 'blocks': []}
        passed.append('default document v2')
        rejects('root slug uniqueness', lambda: Page.objects.create(title='Duplicate', slug=a.slug))
        rejects('sibling slug uniqueness', lambda: Page.objects.create(title='Duplicate', slug='child', parent=a))
        rejects('client UUID uniqueness', lambda: Page.objects.create(title='Duplicate', slug='uuid', client_id=a.client_id))
        rejects('positive revision', lambda: Page.objects.filter(pk=a.pk).update(draft_revision=0))
        rejects('self parent prohibited', lambda: Page.objects.filter(pk=a.pk).update(parent_id=a.pk))
        rejects('canonical slug', lambda: Page.objects.create(title='Bad', slug='BAD'))
        try:
            a.delete()
        except ProtectedError:
            passed.append('parent deletion protected')
        else:
            raise AssertionError('Parent deletion not protected')
        publication = dict(title='A', content=a.content, source_revision=1,
                           published_at=datetime.now(timezone.utc), published_by=user)
        snap = PagePublication.objects.create(page=a, path='/test-a/', is_active=False, **publication)
        a.title = 'New draft title'
        a.content = {'schemaVersion': 2, 'blocks': [], 'test_marker': 'draft'}
        a.save(update_fields=['title', 'content'])
        snap.refresh_from_db()
        assert snap.title == 'A' and 'test_marker' not in snap.content
        passed.append('draft update preserves publication snapshot')
        rejects('inactive publication reserves URL', lambda: PagePublication.objects.create(page=b, path='/test-a/', **publication))
        rejects('canonical public path', lambda: PagePublication.objects.create(page=b, path='/Bad', **publication))
        rejects('positive publication version', lambda: PagePublication.objects.filter(page=a).update(publication_version=0))
        rejects('positive publication source revision', lambda: PagePublication.objects.filter(page=a).update(source_revision=0))
        rejects('one publication per page', lambda: PagePublication.objects.create(page=a, path='/other/', **publication))
        rejects('grant requires subject', lambda: PagePlacementGrant.objects.create(parent=a))
        PagePlacementGrant.objects.create(parent=a, user=user)
        rejects('grant subject uniqueness', lambda: PagePlacementGrant.objects.create(parent=a, user=user))
        SiteConfiguration.objects.get_or_create(pk=1)
        rejects('site settings singleton', lambda: SiteConfiguration.objects.create(pk=2))
        op = dict(user=user, method='PATCH', resource='/api/cms/pages/1/', operation_id=uuid.uuid4(), payload_hash='0' * 64)
        CmsOperation.objects.create(**op)
        rejects('operation key uniqueness', lambda: CmsOperation.objects.create(**op))
        rejects('completed operation requires metadata', lambda: CmsOperation.objects.filter(user=user).update(status='completed'))
        transaction.set_rollback(True)
    guard = CmsSchemaMaintenance(lambda request: HttpResponse('ok'))
    for path in ('/api/pages/', '/api/admin/pages/1/publish/'):
        assert guard(RequestFactory().post(path)).status_code == 503
    assert guard(RequestFactory().get('/api/public/pages/')).status_code == 200
    assert guard(RequestFactory().post('/api/cms/pages/')).status_code == 200
    passed.append('maintenance blocks legacy writes and passes CMS requests to service')
    return passed
