from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0008_service_public_catalog')]
    operations = [migrations.AddField(
        model_name='service', name='instructions',
        field=models.JSONField(default=list, blank=True),
    )]
