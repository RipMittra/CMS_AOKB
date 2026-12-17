import os
import unittest
from unittest.mock import patch, MagicMock
from .services.client import NsiClient, ORIGIN
from .services.parser import NsiError, OID


class ClientTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {'NSI_API_TOKEN': 'test-token'})
        env.start()
        self.addCleanup(env.stop)

    @patch('nsi.services.client.requests.get')
    def test_passport_and_tls(self, get):
        response = get.return_value.__enter__.return_value
        response.status_code = 200
        response.iter_content.return_value = [b'[{"version":"2.10"}]']
        self.assertEqual(NsiClient().latest(), '2.10')
        args, kwargs = get.call_args
        self.assertEqual(args[0], ORIGIN + '/port/rest/passport')
        self.assertEqual(kwargs['params']['identifier'], OID)
        self.assertTrue(kwargs['verify'])
        self.assertFalse(kwargs['allow_redirects'])

    @patch('nsi.services.client.requests.get')
    def test_redirect_is_rejected(self, get):
        get.return_value.__enter__.return_value.status_code = 302
        with self.assertRaises(NsiError):
            NsiClient().latest()

    @patch('nsi.services.client.requests.get')
    def test_invalid_metadata(self, get):
        response = get.return_value.__enter__.return_value
        response.status_code = 200
        response.iter_content.return_value = [b'{"version":"../../invalid"}']
        with self.assertRaises(NsiError):
            NsiClient().latest()

    @patch('nsi.services.client.requests.get')
    def test_download_limit(self, get):
        response = get.return_value.__enter__.return_value
        response.status_code = 200
        response.iter_content.return_value = [b'x'*11]
        with self.assertRaises(NsiError):
            NsiClient()._get('/api/dataFiles/test', 10)
