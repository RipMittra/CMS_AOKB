import copy
from django.test import SimpleTestCase
from .contacts_reorganization import reorganize_contacts


class ContactsReorganizationSafetyTests(SimpleTestCase):
    def setUp(self):
        # Minimal structural fixture: no live database or user Downloads dependency.
        def block(ident, kind, data=None, children=None):
            result = dict(id=ident,type=kind,data=data or {},style={})
            if children is not None:
                result['children'] = children
            return result
        primary = block('block-0e436c56-e98b-4a79-8a7c-9fc935d1a213','text',{'descriptionHtml':'<p>Адрес: Test address</p><p>Телефон CALL-ЦЕНТРА: +7 (000) 000-00-00</p><p>Приемная главного врача: +7 (000) 000-00-01</p><p>E-mail: legal@example.invalid (для юридических лиц)</p>'})
        legal = block('block-579d494d-dfdd-4f2f-bc11-13f6e8aac993','section',{'title':'Реквизиты'},[primary])
        travel = block('block-8f99dd7f-9438-4daf-8c99-5b2c8351d978','section',{'title':'Как добраться'},[])
        paid = block('block-2c6d68e2-a0fb-443f-b059-f5f606010dc6','section',{'title':'Платные услуги'},[block('block-9508a79d-2af5-4bef-8614-d54dff181ce2','text',{'descriptionHtml':'<p>Office: +7 (000) 000-00-02</p>'})])
        units = block('block-1b41862f-0753-455b-8a14-d22c379df358','section',{'title':'Подразделение'},[block('block-43cb9c8e-1b96-4aec-a8b1-13da05a46bca','table',{'rows':[['Office\nАдрес: Test address\nТелефон: +7 (000) 000-00-03']], 'header':False})])
        self.document = dict(schemaVersion=2,blocks=[block('heading','heading',{'text':'Контакты','level':'h1'}),block('block-7962cda5-485c-4510-9294-b8f76595573f','tabs',children=[legal,travel,paid,units])])

    def test_source_is_preserved_and_conversion_cannot_be_applied_twice(self):
        original = copy.deepcopy(self.document)
        converted, _ = reorganize_contacts(self.document)
        self.assertEqual(self.document, original)
        with self.assertRaises(ValueError):
            reorganize_contacts(converted)

    def test_unknown_content_is_not_silently_discarded(self):
        tabs = self.document['blocks'][1]
        paid = next(row for row in tabs['children'] if row['data']['title'] == 'Платные услуги')
        paid['children'][0]['data']['descriptionHtml'] += '<p>Дополнительные согласованные сведения</p>'
        with self.assertRaises(ValueError):
            reorganize_contacts(self.document)
