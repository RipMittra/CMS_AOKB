from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
from django.test import SimpleTestCase
from .navigation_api import valid_target, topics, destination, validate_menu, SECTIONS
from .cms_service import CmsError


class NavigationTopicTests(SimpleTestCase):
    def document(self):
        return {'blocks': [{'id': 'topics-patients', 'type': 'tabs', 'children': [
            {'id': 'admission', 'type': 'section', 'data': {'title': 'Приём'}},
            {'id': 'hidden', 'type': 'section', 'hidden': True, 'data': {'title': 'Скрыто'}}]}]}

    def test_only_visible_topics_are_exposed(self):
        self.assertEqual([x['id'] for x in topics(self.document())], ['admission'])

    def test_topic_resolves_only_in_supplied_publication(self):
        target = {'pageId': 7, 'topicId': 'admission'}
        self.assertIsNone(destination(target, {}))
        pub = SimpleNamespace(path='/patients/', content=self.document())
        query = parse_qs(urlsplit(destination(target, {7: pub})).query)
        key = 'tab_' + '-'.join(format(ord(c), 'x') for c in 'topics-patients')
        self.assertEqual(query, {key: ['admission']})
        self.assertIsNone(destination({'pageId': 7, 'topicId': 'hidden'}, {7: pub}))
        self.assertIsNone(destination(target, {7: SimpleNamespace(path='/patients/', content={'blocks': []})}))

    def test_strict_targets_and_urls(self):
        for value in [{'pageId': True}, {'pageId': 1, 'topicId': ''}, {'pageId': 1, 'topicId': 'x', 'extra': 1}, {'url': 'javascript:alert(1)'}, {'url': 'https://user:password@example.org/'}]:
            with self.subTest(value=value), self.assertRaises(CmsError):
                valid_target(value)
        valid_target({'pageId': 1, 'topicId': 'admission'})
        valid_target({'url': 'https://example.org/'})

    def test_legacy_and_visibility_schema(self):
        menu = [{'id': key, 'target': {'pageId': 1}, 'groups': []} for key, _ in SECTIONS]
        validate_menu(menu)
        menu[0]['hidden'] = True
        menu[1]['groups'] = [{'title': 'Темы', 'links': [{'title': 'Приём', 'hidden': False, 'target': {'pageId': 1, 'topicId': 'admission'}}]}]
        validate_menu(menu)
        menu[0]['hidden'] = 'true'
        with self.assertRaises(CmsError):
            validate_menu(menu)
