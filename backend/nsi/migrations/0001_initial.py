# Additive schema only. No external import or legacy data rewrite.
import uuid
from django.conf import settings
from django.db import migrations, models
from nsi.storage import private_source_storage


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name='NsiDictionary',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('oid', models.CharField(max_length=128, unique=True)),
                ('name', models.CharField(max_length=500)),
            ],
        ),
        migrations.CreateModel(
            name='NsiDictionaryVersion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('dictionary', models.ForeignKey('nsi.nsidictionary', on_delete=models.PROTECT, related_name='versions')),
                ('version', models.CharField(max_length=64)),
                ('checksum', models.CharField(max_length=64)),
                ('source_file', models.FileField(storage=private_source_storage, upload_to='nsi/%Y/%m/', max_length=500)),
                ('status', models.CharField(max_length=16, default='staged', choices=[('staged', 'На проверке'), ('validated', 'Проверена'), ('rejected', 'Отклонена')])),
                ('imported_at', models.DateTimeField(auto_now_add=True)),
                ('imported_by', models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='+')),
            ],
            options={
                'constraints': [models.UniqueConstraint(fields=['dictionary', 'version'], name='nsi_dictionary_version_unique'), models.CheckConstraint(condition=models.Q(status__in=['staged', 'validated', 'rejected']), name='nsi_version_status_valid')],
            },
        ),
        migrations.AddField(model_name='nsidictionary', name='active_version', field=models.ForeignKey('nsi.nsidictionaryversion', null=True, blank=True, on_delete=models.PROTECT, related_name='+')),
        migrations.CreateModel(
            name='NsiMedicalService',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('version', models.ForeignKey('nsi.nsidictionaryversion', on_delete=models.PROTECT, related_name='medical_services')),
                ('external_id', models.PositiveBigIntegerField()),
                ('code', models.CharField(max_length=100, blank=True)),
                ('normalized_code', models.CharField(max_length=100, blank=True)),
                ('name', models.TextField()),
                ('is_active', models.BooleanField()),
                ('date_out', models.DateField(null=True, blank=True)),
            ],
            options={
                'constraints': [models.UniqueConstraint(fields=['version', 'external_id'], name='nsi_version_external_id_unique')],
                'indexes': [models.Index(fields=['version', 'normalized_code'], name='nsi_version_code_idx'), models.Index(fields=['version', 'is_active'], name='nsi_version_active_idx')],
            },
        ),
        migrations.CreateModel(
            name='NsiVersionMatch',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('old_record', models.ForeignKey('nsi.nsimedicalservice', on_delete=models.PROTECT, related_name='version_matches')),
                ('target_version', models.ForeignKey('nsi.nsidictionaryversion', on_delete=models.PROTECT, related_name='+')),
                ('new_record', models.ForeignKey('nsi.nsimedicalservice', null=True, blank=True, on_delete=models.PROTECT, related_name='+')),
                ('state', models.CharField(max_length=16, choices=[('exact', 'Совпадение'), ('review', 'Проверка'), ('approved', 'Подтверждено'), ('rejected', 'Отклонено'), ('missing', 'Отсутствует')])),
                ('checked_by', models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='+')),
                ('checked_at', models.DateTimeField(null=True, blank=True)),
                ('reason', models.TextField(blank=True)),
            ],
            options={
                'constraints': [models.UniqueConstraint(fields=['old_record', 'target_version'], name='nsi_version_match_unique'), models.CheckConstraint(condition=models.Q(state__in=['exact', 'review', 'approved', 'rejected', 'missing']), name='nsi_match_state_valid'), models.CheckConstraint(condition=~models.Q(state__in=['exact', 'approved']) | models.Q(new_record__isnull=False), name='nsi_match_target_required'), models.CheckConstraint(condition=~models.Q(state='missing') | models.Q(new_record__isnull=True), name='nsi_missing_no_target')],
            },
        ),
    ]
