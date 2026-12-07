import unittest
from pages.block_validation import validate_content


class BlockValidationTests(unittest.TestCase):
    def test_card_policy_and_table(self):
        validate_content({'blocks':[{'id':'g','type':'cardGroup','children':[{'id':'c','type':'card','children':[{'id':'t','type':'text'}]}]}]})
        for block in [
            {'id':'g','type':'cardGroup','children':[{'id':'t','type':'text'}]},
            {'id':'table','type':'table','settings':{'rows':[['a','b'],['c']]}},
        ]:
            with self.assertRaises(ValueError):
                validate_content({'blocks':[block]})
        validate_content({'blocks':[{'id':'table','type':'table','settings':{'rows':[['a','b']], 'header':True}}]})

    def test_nested_valid(self):
        validate_content({'blocks': [{'id': 'c', 'type': 'container', 'children': [{'id': 't', 'type': 'text'}]}]})

    def test_invalid_documents(self):
        cases = [None, {}, {'blocks': [{'id': 'x', 'type': 'script'}]},
                 {'blocks': [{'id': 'x', 'type': 'text'}, {'id': 'x', 'type': 'image'}]},
                 {'blocks': [{'id': 'x', 'type': 'text', 'children': [{'id': 'y', 'type': 'image'}]}]},
                 {'blocks': [{'id': 'c', 'type': 'container', 'children': [{'id': 'h', 'type': 'hero'}]}]}]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                validate_content(case)

    def test_depth(self):
        node = {'id': 't', 'type': 'text'}
        for i in range(6):
            node = {'id': str(i), 'type': 'container', 'children': [node]}
        with self.assertRaises(ValueError):
            validate_content({'blocks': [node]})
