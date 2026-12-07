from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0015_news_directory')]

    operations = [
        migrations.CreateModel(
            name='ContactDirectory',
            fields=[
                ('id', models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)),
                ('draft_block', models.JSONField(blank=True, null=True)),
                ('published_block', models.JSONField(blank=True, null=True)),
                ('revision', models.PositiveBigIntegerField(default=1)),
            ],
            options={
                'constraints': [models.CheckConstraint(condition=models.Q(id=1), name='contact_directory_singleton')],
            },
        ),
    ]
