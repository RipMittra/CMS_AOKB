from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0013_servicepublication_locations')]
    operations = [
        migrations.AlterField(
            model_name='pricelistrevision', name='valid_from',
            field=models.DateField(null=True, blank=True),
        ),
        migrations.AlterField(
            model_name='priceitem', name='unit',
            field=models.CharField(max_length=100, blank=True),
        ),
    ]
