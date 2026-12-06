from django.test import SimpleTestCase
from .page_document import normalize_document


class DocumentTests(SimpleTestCase):
    def test_migration_and_idempotence(self):
        doc = normalize_document({'blocks':[{'id':'t','type':'text','settings':{'description':'hello','fontSize':24}}]})
        self.assertEqual(doc['schemaVersion'],2)
        self.assertEqual(doc['blocks'][0]['data'], {'description':'hello'})
        self.assertEqual(doc,normalize_document(doc))

    def test_invalid(self):
        for settings in [{'width':'url(x)'},{'fontSize':-1},{'responsive':{'bad':{}}},{'layout':{'columns':9}}]:
            with self.assertRaises(ValueError):
                normalize_document({'blocks':[{'id':'t','type':'text','settings':settings}]})
        with self.assertRaises(ValueError):
            normalize_document({'schemaVersion':3,'blocks':[]})
