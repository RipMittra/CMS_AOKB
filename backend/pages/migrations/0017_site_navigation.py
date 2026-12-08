from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0016_contact_directory')]
    operations = [
        migrations.AddField('siteconfiguration', 'navigation_draft', models.JSONField(blank=True, null=True)),
        migrations.AddField('siteconfiguration', 'navigation_published', models.JSONField(blank=True, null=True)),
        migrations.AddField('siteconfiguration', 'navigation_revision', models.PositiveBigIntegerField(default=0)),
    ]
