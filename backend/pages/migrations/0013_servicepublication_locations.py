from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0012_servicelocation_opening_hours')]

    operations = [
        migrations.AddField(
            model_name='servicepublication',
            name='locations',
            field=models.JSONField(blank=True, default=list),
        ),
    ]
