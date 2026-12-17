from django.test import SimpleTestCase
from .transfer_content import separate_price_fragments

class TransferPriceFragmentsTests(SimpleTestCase):
    def test_description_and_instructions_survive(self):
        text, removed = separate_price_fragments('Описание отделения. Стоимость 1 900 руб. Запись по телефону. Подготовка обязательна.')
        self.assertIn('Описание отделения.', text)
        self.assertIn('Запись по телефону. Подготовка обязательна.', text)
        self.assertEqual(removed, ['1 900 руб.'])

    def test_multiple_amounts_and_currency_symbol(self):
        text, removed = separate_price_fragments('Приём 1900 ₽; повторный 1 800,50 рублей. Адрес сохранён.')
        self.assertEqual(len(removed), 2)
        self.assertIn('Адрес сохранён.', text)

    def test_ordinary_words_are_preserved(self):
        original = 'Рубрика: порядок обращения. Кабинет 302. Телефон 222-888.'
        self.assertEqual(separate_price_fragments(original), (original, []))
