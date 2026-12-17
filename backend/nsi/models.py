"""Versioned NSI data. Federal rows are not editable through ordinary CMS forms."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from .storage import private_source_storage


class NsiDictionary(models.Model):
    oid = models.CharField(max_length=128, unique=True)
    name = models.CharField(max_length=500)
    active_version = models.ForeignKey('nsi.NsiDictionaryVersion', null=True, blank=True,
                                       on_delete=models.PROTECT, related_name='+')

    def clean(self):
        super().clean()
        if self.active_version_id and self.active_version.dictionary_id != self.pk:
            raise ValidationError({'active_version': 'Версия принадлежит другому справочнику.'})


class NsiDictionaryVersion(models.Model):
    dictionary = models.ForeignKey('nsi.NsiDictionary', on_delete=models.PROTECT, related_name='versions')
    version = models.CharField(max_length=64)
    checksum = models.CharField(max_length=64)
    source_file = models.FileField(storage=private_source_storage, upload_to='nsi/%Y/%m/', max_length=500)
    status = models.CharField(max_length=16, default='staged',
                              choices=[('staged', 'На проверке'), ('validated', 'Проверена'), ('rejected', 'Отклонена')])
    imported_at = models.DateTimeField(auto_now_add=True)
    imported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='+')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['dictionary', 'version'], name='nsi_dictionary_version_unique'),
            models.CheckConstraint(condition=models.Q(status__in=['staged', 'validated', 'rejected']), name='nsi_version_status_valid'),
        ]


class NsiMedicalService(models.Model):
    version = models.ForeignKey('nsi.NsiDictionaryVersion', on_delete=models.PROTECT, related_name='medical_services')
    external_id = models.PositiveBigIntegerField()
    code = models.CharField(max_length=100, blank=True)
    normalized_code = models.CharField(max_length=100, blank=True)
    name = models.TextField()
    is_active = models.BooleanField()
    date_out = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['version', 'external_id'], name='nsi_version_external_id_unique'),
        ]
        indexes = [
            models.Index(fields=['version', 'normalized_code'], name='nsi_version_code_idx'),
            models.Index(fields=['version', 'is_active'], name='nsi_version_active_idx'),
        ]


class NsiVersionMatch(models.Model):
    old_record = models.ForeignKey('nsi.NsiMedicalService', on_delete=models.PROTECT, related_name='version_matches')
    target_version = models.ForeignKey('nsi.NsiDictionaryVersion', on_delete=models.PROTECT, related_name='+')
    new_record = models.ForeignKey('nsi.NsiMedicalService', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    state = models.CharField(max_length=16, choices=[('exact', 'Совпадение'), ('review', 'Проверка'),
        ('approved', 'Подтверждено'), ('rejected', 'Отклонено'), ('missing', 'Отсутствует')])
    checked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='+')
    checked_at = models.DateTimeField(null=True, blank=True)
    reason = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['old_record', 'target_version'], name='nsi_version_match_unique'),
            models.CheckConstraint(condition=models.Q(state__in=['exact', 'review', 'approved', 'rejected', 'missing']), name='nsi_match_state_valid'),
            models.CheckConstraint(condition=(~models.Q(state__in=['exact', 'approved']) | models.Q(new_record__isnull=False)), name='nsi_match_target_required'),
            models.CheckConstraint(condition=(~models.Q(state='missing') | models.Q(new_record__isnull=True)), name='nsi_missing_no_target'),
        ]

    def clean(self):
        super().clean()
        if self.old_record_id and self.target_version_id:
            if self.old_record.version.dictionary_id != self.target_version.dictionary_id:
                raise ValidationError({'target_version': 'Версия другого справочника.'})
            if self.old_record.version_id == self.target_version_id:
                raise ValidationError({'target_version': 'Необходимо выбрать другую версию.'})
        if self.new_record_id and self.new_record.version_id != self.target_version_id:
            raise ValidationError({'new_record': 'Запись не принадлежит целевой версии.'})
