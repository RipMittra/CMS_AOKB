import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0028_visitor_review_details')]

    operations = [
        migrations.AddField(
            model_name='visitorreview', name='policy_reference',
            field=models.CharField(max_length=64, blank=True, default=''),
        ),
        migrations.CreateModel(
            name='ReviewSettings',
            fields=[
                ('id', models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)),
                ('placement', models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='pages.page',
                )),
                ('policy', models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='pages.page',
                )),
            ],
        ),
    ]
