from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0023_service_excel_source')]

    operations = [
        migrations.AddField(
            model_name='paidservicelist', name='catalog_published',
            field=models.JSONField(null=True, blank=True),
        ),
    ]
