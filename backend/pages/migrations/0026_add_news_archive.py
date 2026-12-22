from django.db import migrations


def add_news_archive(apps, schema_editor):
    page = apps.get_model('pages', 'Page')
    page.objects.using(schema_editor.connection.alias).get_or_create(
        slug='news',
        parent=None,
        defaults={
            'title': 'Все новости',
            'content': {
                'schemaVersion': 2,
                'blocks': [{
                    'id': 'news-archive',
                    'type': 'news',
                    'name': 'Все новости',
                    'data': {'title': 'Все новости', 'newsMode': 'archive', 'items': []},
                    'style': {},
                    'responsive': {},
                }],
            },
        },
    )


class Migration(migrations.Migration):
    dependencies = [('pages', '0025_service_manual_price_origin')]

    operations = [migrations.RunPython(add_news_archive, migrations.RunPython.noop)]
