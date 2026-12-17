"""Exercise the browser's real session + CSRF path, without force_authenticate."""
import uuid
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient
from .models import Service, PriceListRevision

class ServiceFormSessionTests(TestCase):
    def setUp(self):
        account=get_user_model().objects.create_user(username='form-editor')
        account.groups.add(Group.objects.get_or_create(name='Editor')[0])
        self.client=APIClient(enforce_csrf_checks=True)
        self.client.force_login(account)
        response=self.client.get('/api/auth/csrf/')
        self.token=response.data['csrfToken']

    def post(self,path,data):
        return self.client.post(path,data,format='json',HTTP_X_CSRFTOKEN=self.token)

    def test_create_validation_and_same_operation_replay(self):
        data={'operation_id':str(uuid.uuid4()),'client_id':str(uuid.uuid4()),
              'draft':{'title':'Session form','slug':'session-form','content':{'schemaVersion':2,'blocks':[]},
                       'sources':[{'url':'https://example.com/'}]}}
        response=self.post('/api/cms/services/',data)
        self.assertEqual(response.status_code,400,response.data)
        self.assertEqual(Service.objects.count(),0)
        data['draft']['sources']=[]
        response=self.post('/api/cms/services/',data)
        self.assertEqual(response.status_code,201,response.data)
        repeated=self.post('/api/cms/services/',data)
        self.assertEqual(repeated.status_code,200,repeated.data)
        self.assertEqual(repeated['Idempotency-Replayed'],'true')
        self.assertEqual(Service.objects.count(),1)

    def test_prices_share_session_body_handling_and_require_confirmation(self):
        data={'operation_id':str(uuid.uuid4()),'title':'Test only',
              'source_url':'https://aokb28.su/','valid_from':'2026-12-02'}
        # An ordinary editor may read prices, but cannot create or confirm.
        self.assertEqual(self.post('/api/cms/price-workspace/revisions/',data).status_code,403)
        account=get_user_model().objects.get(username='form-editor')
        account.groups.add(Group.objects.get_or_create(name='Administrator')[0])
        self.assertEqual(self.post('/api/cms/price-revisions/',data).status_code,409)
        response=self.post('/api/cms/price-workspace/revisions/',data)
        self.assertEqual(response.status_code,201,response.data)
        self.assertFalse(response.data['confirmed'])
        revision_id=response.data['id']
        response=self.post('/api/cms/price-workspace/revisions/'+revision_id+'/confirm/',
                           {'operation_id':str(uuid.uuid4()),'expected_revision':1,'verified':False})
        self.assertEqual(response.status_code,400,response.data)
        self.assertIsNone(PriceListRevision.objects.get(pk=revision_id).confirmed_at)
