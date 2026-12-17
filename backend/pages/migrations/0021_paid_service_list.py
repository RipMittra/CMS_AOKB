from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('pages', '0020_service_nsi_foundation')]
    operations = [migrations.CreateModel(name='PaidServiceList', fields=[
        ('id', models.PositiveSmallIntegerField(primary_key=True,default=1,editable=False,serialize=False)),
        ('draft', models.JSONField(default=dict)), ('published',models.JSONField(null=True,blank=True)),
        ('revision',models.PositiveBigIntegerField(default=1)),
    ],options={'constraints':[models.CheckConstraint(condition=models.Q(id=1),name='paid_service_list_singleton')]})]
