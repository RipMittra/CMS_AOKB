from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0021_paid_service_list')]

    operations = [
        migrations.AddField(
            model_name='service', name='manual_price',
            field=models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True),
        ),
        migrations.AddField(
            model_name='servicepublication', name='manual_price',
            field=models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True),
        ),
    ]
