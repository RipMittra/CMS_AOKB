from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0014_price_source_optional_fields')]

    operations = [
        migrations.CreateModel(
            name='NewsDirectory',
            fields=[
                ('id', models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)),
                ('draft_items', models.JSONField(default=list)),
                ('published_items', models.JSONField(blank=True, null=True)),
                ('revision', models.PositiveBigIntegerField(default=1)),
            ],
            options={
                'constraints': [models.CheckConstraint(condition=models.Q(id=1), name='news_directory_singleton')],
            },
        ),
    ]
