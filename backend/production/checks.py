"""Run with python -m production.checks. Does not read user accounts or write the database."""
import os
import secrets
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.production')
import django
django.setup()
from django.conf import settings
from django.http import JsonResponse
from django.test import Client, RequestFactory, override_settings
from django.contrib.auth.backends import ModelBackend
from redis.exceptions import RedisError
from rest_framework.exceptions import Throttled
from . import login, public_cache
from .edge import ClientAddress


class Checks(unittest.TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.req = self.factory.post('/api/auth/login/', REMOTE_ADDR='192.0.2.1')
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.enterContext(patch.object(public_cache, 'VERSION', Path(root.name) / 'epoch'))
        self.enterContext(override_settings(PUBLIC_CACHE=True))
        public_cache.invalidate()

    def test_gateway(self):
        handler = ClientAddress(lambda req: JsonResponse({'ip':req.META['REMOTE_ADDR']}))
        self.req.META['HTTP_X_REAL_IP'] = '192.0.2.9'
        self.assertEqual(handler(self.req).status_code, 403)
        self.req.META['REMOTE_ADDR'] = settings.GATEWAY_IP
        self.assertEqual(handler(self.req).status_code, 200)
        self.assertEqual(self.req.META['REMOTE_ADDR'], '192.0.2.9')
        self.assertTrue(self.req.is_secure())

    def test_cache_scope(self):
        for url in ('/api/auth/me/','/api/cms/pages/','/preview','/api/public/services/?q=abc'):
            self.assertIsNone(public_cache.cache_key(self.factory.get(url)))
        for headers in ({'HTTP_COOKIE':'x=1'}, {'HTTP_AUTHORIZATION':'test'}, {'HTTP_RANGE':'bytes=0-9'}):
            self.assertIsNone(public_cache.cache_key(self.factory.get('/api/public/navigation/', **headers)))

    def test_public_page(self):
        cache = {}
        client = Client(HTTP_HOST='backend', REMOTE_ADDR='192.0.2.7')
        with patch.object(public_cache.pages,'get',side_effect=cache.get), patch.object(
                public_cache.pages,'setex',side_effect=lambda k,t,v:cache.update({k:v})), patch(
                'pages.cms_api.resolve_public_page',return_value={'title':'v1'}) as resolve:
            url = '/api/public/pages/resolve/?path=/contacts/'
            self.assertEqual(client.get(url)['X-AOKB-Cache'],'MISS')
            self.assertEqual(client.get(url)['X-AOKB-Cache'],'HIT')
            self.assertEqual(resolve.call_count,1)
            resolve.return_value = {'title':'v2'}
            public_cache.invalidate()
            self.assertEqual(client.get(url).json()['title'],'v2')

    def test_all_public_routes(self):
        for url in public_cache.TTL:
            req = self.factory.get(url, HTTP_HOST='backend')
            self.assertIsNotNone(public_cache.cache_key(req), url)

    def test_write_and_read_fallback(self):
        with patch.object(public_cache, 'invalidate') as rotate:
            handler = public_cache.PublicCache(lambda req: JsonResponse({}))
            handler(self.factory.post('/api/cms/pages/'))
            rotate.assert_called_once()
            handler(self.factory.post('/api/auth/login/'))
            rotate.assert_called_once()
        with patch.object(public_cache.pages,'get',side_effect=RedisError()), self.assertLogs(public_cache.log):
            result = handler(self.factory.get('/api/public/navigation/', HTTP_HOST='backend'))
            self.assertEqual(result.status_code,200)
            self.assertNotIn('X-AOKB-Cache',result)

    def test_denial(self):
        with patch.object(login.limits,'eval',return_value=900), patch.object(ModelBackend,'authenticate') as check:
            with self.assertRaises(Throttled) as error:
                login.LimitedBackend().authenticate(self.req,'user','dummy')
            self.assertEqual(error.exception.wait,900)
            check.assert_not_called()

    def test_failure_is_closed(self):
        with patch.object(login.limits,'eval',side_effect=RedisError()), self.assertLogs(login.log), self.assertRaises(login.Unavailable):
            login.LimitedBackend().authenticate(self.req,'user','dummy')

    def test_login_http(self):
        client = Client(enforce_csrf_checks=True, HTTP_HOST=settings.ALLOWED_HOSTS[0],
                        REMOTE_ADDR=settings.GATEWAY_IP, HTTP_X_REAL_IP='192.0.2.8')
        url = '/api/auth/login/'
        body = {'username':'test','password':'dummy'}
        origin = 'https://' + settings.ALLOWED_HOSTS[0]
        with patch.object(login.limits,'eval',return_value=900) as store:
            self.assertEqual(client.post(url,body,HTTP_ORIGIN=origin).status_code,403)
            store.assert_not_called()
            token = client.get('/api/auth/csrf/').json()['csrfToken']
            result = client.post(url,body,HTTP_ORIGIN=origin,HTTP_X_CSRFTOKEN=token)
            self.assertEqual(result.status_code,429)
            self.assertEqual(result['Retry-After'],'900')

    @unittest.skipUnless(os.getenv('CHECK_REDIS') == '1','requires both Compose Redis instances')
    def test_atomic_limits(self):
        prefix = 'probe:'+secrets.token_hex(16)+':'
        keys = [prefix+str(i) for i in range(5)]
        store = login.limits
        self.addCleanup(store.delete,*keys)
        self.assertTrue(public_cache.pages.ping())
        for turn,seconds in enumerate((900,3600,14400)):
            store.delete(keys[1])
            for i in range(5):
                token = str((turn,i))
                self.assertEqual(store.eval(login.RESERVE,5,*keys,token,5),0)
                if i == 4:
                    self.assertGreater(store.eval(login.RESERVE,5,*keys,'extra',5),0)
                self.assertEqual(store.eval(login.FINISH,5,*keys,token,5,'fail'),seconds if i==4 else 0)
            self.assertGreater(store.eval(login.RESERVE,5,*keys,'extra',5),0)
        store.delete(keys[1])
        self.assertEqual(store.eval(login.RESERVE,5,*keys,'success',5),0)
        store.eval(login.FINISH,5,*keys,'success',5,'ok')
        self.assertEqual(store.zcard(keys[0]),0)


if __name__ == '__main__':
    unittest.main()
