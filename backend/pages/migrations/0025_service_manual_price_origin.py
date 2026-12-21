from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0024_paid_service_catalog_publication')]

    operations = [
        migrations.AddField(
            model_name='service', name='manual_price_origin',
            field=models.JSONField(null=True, blank=True),
        ),
    ]
