from django.core.management.base import BaseCommand
from pages.models import Page
from pages.block_validation import validate_content


class Command(BaseCommand):
    help = 'Create an editable demo page without overwriting existing content'

    def handle(self, *args, **options):
        content = validate_content({'blocks': [
            {'id':'demo-heading', 'type':'heading', 'name':'Заголовок', 'settings':{'text':'Добро пожаловать в АОКБ', 'level':'h1'}},
            {'id':'demo-text', 'type':'text', 'name':'Описание', 'settings':{'description':'Добавьте блоки и настройте страницу. Изменения сохраняются в PostgreSQL.'}},
        ]})
        _, created = Page.objects.get_or_create(slug='demo', defaults={'title':'Демонстрационная страница', 'content':content})
        self.stdout.write('Demo page created' if created else 'Existing demo page preserved')
