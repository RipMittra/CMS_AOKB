from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0011_service_publication_content')]

    operations = [
        migrations.AddField(
            model_name='servicelocation',
            name='opening_hours',
            field=models.CharField(blank=True, default='', max_length=500),
            preserve_default=False,
        ),
    ]
