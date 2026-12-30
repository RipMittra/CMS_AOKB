import uuid
from django.conf import settings
from django.db import models
from nsi.storage import private_source_storage
from django.core.validators import RegexValidator


def empty_document():
    return {'schemaVersion': 2, 'blocks': []}


class VisitorReview(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'На проверке'
        PUBLISHED = 'published', 'Опубликован'
        CLOSED = 'closed', 'Закрыт'

    name = models.CharField(max_length=80)
    text = models.TextField(max_length=3000)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    contact = models.CharField(max_length=160, blank=True, default='')
    policy_reference = models.CharField(max_length=64, blank=True, default='')
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    submitted_at = models.DateTimeField(auto_now_add=True)
    moderated_at = models.DateTimeField(null=True, blank=True)
    moderated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
    )

    class Meta:
        indexes = [models.Index(fields=['status', '-id'], name='visitor_review_queue')]
        constraints = [models.CheckConstraint(
            condition=models.Q(rating__isnull=True) | models.Q(rating__range=(1, 5)),
            name='visitor_review_rating_range',
        )]


class ReviewSettings(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    placement = models.ForeignKey('Page', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    policy = models.ForeignKey('Page', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')


class PricePosition(models.Model):
    """Stable identity of a tariff across revisions; does not contain a price."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='+')


class PriceListRevision(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=300)
    source_url = models.URLField(max_length=2048)
    valid_from = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    draft_revision = models.PositiveBigIntegerField(default=1, editable=False)
    document = models.ForeignKey('pages.MediaAsset', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    document_sha256 = models.CharField(max_length=64, blank=True)
    confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', 'id']
        constraints = [
            models.CheckConstraint(condition=models.Q(valid_until__isnull=True) | models.Q(valid_until__gte=models.F('valid_from')), name='price_revision_dates'),
            models.CheckConstraint(condition=models.Q(draft_revision__gte=1), name='price_draft_revision_positive'),
        ]


class PriceItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    revision = models.ForeignKey(PriceListRevision, on_delete=models.PROTECT, related_name='items')
    position = models.ForeignKey('pages.PricePosition', null=True, blank=True, on_delete=models.PROTECT, related_name='items')
    service_type = models.CharField(max_length=12, null=True, blank=True, choices=[('medical', 'Медицинская'), ('nonmedical', 'Немедицинская')])
    nsi = models.ForeignKey('nsi.NsiMedicalService', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    code = models.CharField(max_length=100, blank=True)
    title = models.CharField(max_length=500)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    unit = models.CharField(max_length=100, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gte=0), name='price_amount_nonnegative'),
            models.UniqueConstraint(fields=['revision', 'position'], name='price_revision_position_unique'),
            models.CheckConstraint(condition=(models.Q(service_type__isnull=True, nsi__isnull=True)
                | models.Q(service_type__isnull=False, service_type='medical', nsi__isnull=False)
                | models.Q(service_type__isnull=False, service_type='nonmedical', nsi__isnull=True)), name='price_type_nsi_consistent'),
        ]


class MediaAsset(models.Model):
    file = models.FileField(upload_to='images/%Y/%m/')
    original_name = models.CharField(max_length=255)
    alt = models.CharField(max_length=500, blank=True)
    caption = models.TextField(blank=True)
    mime_type = models.CharField(max_length=50)
    size = models.PositiveIntegerField()
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)


class Page(models.Model):
    title = models.CharField(
        max_length=200,
        verbose_name='Название страницы'
    )

    slug = models.SlugField(
        max_length=200,
        validators=[RegexValidator(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', 'Use a canonical URL segment.')],
        verbose_name='Адрес страницы'
    )

    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_pages',
        verbose_name='Автор'
    )

    content = models.JSONField(
        default=empty_document,
        blank=True,
        verbose_name='Содержимое страницы'
    )

    published_content = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Опубликованное содержимое'
    )

    is_published = models.BooleanField(
        default=False,
        verbose_name='Опубликована'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Дата обновления'
    )

    client_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.PROTECT, related_name='children')
    seo_title = models.CharField(max_length=200, blank=True)
    seo_description = models.CharField(max_length=500, blank=True)
    draft_revision = models.PositiveBigIntegerField(default=1, editable=False)

    class Meta:
        verbose_name = 'Страница'
        verbose_name_plural = 'Страницы'
        ordering = ['title']
        constraints = [
            models.UniqueConstraint(fields=['parent', 'slug'], condition=models.Q(parent__isnull=False), name='page_sibling_slug_unique'),
            models.UniqueConstraint(fields=['slug'], condition=models.Q(parent__isnull=True), name='page_root_slug_unique'),
            models.CheckConstraint(condition=models.Q(draft_revision__gte=1), name='page_revision_positive'),
            models.CheckConstraint(condition=~models.Q(id=models.F('parent_id')), name='page_not_own_parent'),
            models.CheckConstraint(condition=models.Q(slug__regex=r'^[a-z0-9]+(?:-[a-z0-9]+)*$'), name='page_slug_canonical'),
        ]

    def __str__(self):
        return self.title


class PagePublication(models.Model):
    page = models.OneToOneField(Page, on_delete=models.PROTECT, related_name='publication')
    title = models.CharField(max_length=200)
    path = models.CharField(max_length=1024, unique=True)
    content = models.JSONField(default=empty_document)
    seo_title = models.CharField(max_length=200, blank=True)
    seo_description = models.CharField(max_length=500, blank=True)
    source_revision = models.PositiveBigIntegerField()
    publication_version = models.PositiveBigIntegerField(default=1)
    published_at = models.DateTimeField()
    published_by = models.ForeignKey('auth.User', null=True, on_delete=models.SET_NULL, related_name='page_publications')
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(source_revision__gte=1), name='publication_source_positive'),
            models.CheckConstraint(condition=models.Q(publication_version__gte=1), name='publication_version_positive'),
            models.CheckConstraint(condition=models.Q(path__regex=r'^/([a-z0-9]+(-[a-z0-9]+)*/)*$'), name='publication_path_canonical'),
        ]


class NewsDirectory(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    draft_items = models.JSONField(default=list)
    published_items = models.JSONField(null=True, blank=True)
    revision = models.PositiveBigIntegerField(default=1)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name='news_directory_singleton')]


class ContactDirectory(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    draft_block = models.JSONField(null=True, blank=True)
    published_block = models.JSONField(null=True, blank=True)
    revision = models.PositiveBigIntegerField(default=1)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name='contact_directory_singleton')]


class SiteConfiguration(models.Model):
    navigation_draft = models.JSONField(null=True, blank=True)
    navigation_published = models.JSONField(null=True, blank=True)
    navigation_revision = models.PositiveBigIntegerField(default=0)
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    home_page = models.OneToOneField(Page, null=True, blank=True, on_delete=models.PROTECT, related_name='home_configuration')
    structure_version = models.PositiveBigIntegerField(default=0)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name='site_configuration_singleton')]


class PagePlacementGrant(models.Model):
    parent = models.ForeignKey(Page, on_delete=models.CASCADE, related_name='placement_grants')
    user = models.ForeignKey('auth.User', null=True, blank=True, on_delete=models.CASCADE)
    group = models.ForeignKey('auth.Group', null=True, blank=True, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=(models.Q(user__isnull=False, group__isnull=True) | models.Q(user__isnull=True, group__isnull=False)), name='placement_exactly_one_subject'),
            models.UniqueConstraint(fields=['parent', 'user'], condition=models.Q(user__isnull=False), name='placement_user_unique'),
            models.UniqueConstraint(fields=['parent', 'group'], condition=models.Q(group__isnull=False), name='placement_group_unique'),
        ]


class CmsOperation(models.Model):
    operation_id = models.UUIDField()
    user = models.ForeignKey('auth.User', on_delete=models.PROTECT)
    method = models.CharField(max_length=10)
    resource = models.CharField(max_length=255)
    payload_hash = models.CharField(max_length=64)
    status = models.CharField(max_length=12, choices=[('pending', 'Pending'), ('completed', 'Completed')], default='pending')
    result = models.JSONField(null=True, blank=True)
    response_status = models.PositiveSmallIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'method', 'resource', 'operation_id'], name='cms_operation_unique'),
            models.CheckConstraint(condition=(models.Q(status='pending', completed_at__isnull=True, expires_at__isnull=True, response_status__isnull=True) | models.Q(status='completed', completed_at__isnull=False, expires_at__isnull=False, response_status__isnull=False)), name='cms_operation_state_valid'),
        ]


class MedicalUnitDraft(models.Model):
    """Shared data; editing the draft never replaces a published snapshot."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField('Название', max_length=300)
    slug = models.SlugField(max_length=200, unique=True, validators=[
        RegexValidator(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', 'Use a canonical URL segment.')])
    summary = models.CharField('Краткое описание', max_length=1000, blank=True)
    content = models.JSONField('Блочное содержимое', default=empty_document, blank=True)
    source_url = models.URLField('Официальный источник', max_length=2048, blank=True)
    source_checked_at = models.DateTimeField(null=True, blank=True)
    source_note = models.CharField(max_length=500, blank=True)
    draft_revision = models.PositiveBigIntegerField(default=1, editable=False)
    published_snapshot = models.JSONField(default=dict, blank=True, editable=False)
    published_revision = models.PositiveBigIntegerField(default=0, editable=False)
    published_at = models.DateTimeField(null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ['title', 'id']
        constraints = [
            models.CheckConstraint(condition=models.Q(draft_revision__gte=1), name='%(class)s_revision_positive'),
            models.CheckConstraint(condition=models.Q(slug__regex=r'^[a-z0-9]+(?:-[a-z0-9]+)*$'), name='%(class)s_slug_canonical'),
            models.CheckConstraint(condition=(
                models.Q(published_revision=0, published_at__isnull=True, published_snapshot={}) |
                (models.Q(published_revision__gte=1, published_revision__lte=models.F('draft_revision'), published_at__isnull=False)
                 & ~models.Q(published_snapshot={}))
            ), name='%(class)s_publication_consistent'),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError
        from .page_document import normalize_document
        from .block_validation import CATALOG_CONTENT_TYPES
        super().clean()
        try:
            document = normalize_document(self.content)
            def validate_blocks(blocks):
                for block in blocks:
                    if block['type'] not in CATALOG_CONTENT_TYPES:
                        raise ValueError('Only description blocks are allowed in a medical unit.')
                    validate_blocks(block.get('children', []))
            validate_blocks(document['blocks'])
            self.content = document
        except (ValueError, TypeError, KeyError) as error:
            raise ValidationError({'content': str(error)}) from error

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class MedicalCenter(MedicalUnitDraft):
    hours = models.CharField('Режим работы', max_length=500, blank=True)

    class Meta(MedicalUnitDraft.Meta):
        abstract = False
        verbose_name = 'Медицинский центр'
        verbose_name_plural = 'Медицинские центры'


class MedicalDepartment(MedicalUnitDraft):
    slug = models.SlugField(max_length=200, validators=[
        RegexValidator(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', 'Use a canonical URL segment.')])
    center = models.ForeignKey(MedicalCenter, on_delete=models.PROTECT, related_name='departments', verbose_name='Центр')
    hours = models.CharField('Режим работы', max_length=500, blank=True)

    class Meta(MedicalUnitDraft.Meta):
        abstract = False
        verbose_name = 'Отделение центра'
        verbose_name_plural = 'Отделения центров'
        constraints = MedicalUnitDraft.Meta.constraints + [
            models.UniqueConstraint(fields=['center','slug'], name='department_center_slug_unique'),
        ]

# Services: draft aggregate only. Public snapshots are a separate implementation stage.
class EmployeeRecord(models.Model):
    """Shared employee data, independent of CMS pages and their layouts."""
    client_id = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    source_page = models.OneToOneField(Page, null=True, blank=True, on_delete=models.PROTECT, related_name='employee_record')
    draft = models.JSONField(default=dict)
    published = models.JSONField(null=True, blank=True)
    draft_revision = models.PositiveBigIntegerField(default=1)
    source_revision = models.PositiveBigIntegerField(default=0)
    publication_version = models.PositiveBigIntegerField(default=0)
    is_active = models.BooleanField(default=False)


class ServiceCategory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=200, unique=True, validators=[RegexValidator(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', 'Use a canonical URL segment.')])
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'title', 'id']


class Service(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=200, unique=True, validators=[RegexValidator(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', 'Use a canonical URL segment.')])
    official_title = models.CharField(max_length=500, blank=True)
    service_type = models.CharField(max_length=12, null=True, blank=True, choices=[('medical', 'Медицинская'), ('nonmedical', 'Немедицинская')])
    nsi = models.ForeignKey('nsi.NsiMedicalService', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    summary = models.CharField(max_length=1000, blank=True)
    manual_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    manual_price_origin = models.JSONField(null=True, blank=True)
    instructions = models.JSONField(default=list, blank=True)
    price_links = models.JSONField(default=list, blank=True)
    search_aliases = models.JSONField(default=list, blank=True)
    categories = models.ManyToManyField(ServiceCategory, blank=True)
    content = models.JSONField(default=empty_document)
    conditions = models.CharField(max_length=10, default='unknown', choices=[(x,x) for x in ('unknown','oms','paid','both')])
    referral_required = models.BooleanField(null=True, blank=True, default=None)
    age_note = models.CharField(max_length=500, blank=True)
    required_documents = models.CharField(max_length=2000, blank=True)
    sources = models.JSONField(default=list, blank=True)
    review_note = models.CharField(max_length=1000, blank=True)
    draft_revision = models.PositiveBigIntegerField(default=1, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title', 'id']
        constraints = [
            models.CheckConstraint(condition=models.Q(draft_revision__gte=1), name='service_revision_positive'),
            models.CheckConstraint(condition=models.Q(slug__regex=r'^[a-z0-9]+(?:-[a-z0-9]+)*$'), name='service_slug_canonical'),
            models.CheckConstraint(condition=models.Q(conditions__in=['unknown','oms','paid','both']), name='service_conditions_valid'),
            models.CheckConstraint(condition=(models.Q(service_type__isnull=True, nsi__isnull=True)
                | models.Q(service_type__isnull=False, service_type='medical', nsi__isnull=False)
                | models.Q(service_type__isnull=False, service_type='nonmedical', nsi__isnull=True)), name='service_type_nsi_consistent'),
        ]


class ServiceVariant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='variants')
    title = models.CharField(max_length=300)
    summary = models.CharField(max_length=1000, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order','id']


class ServiceLocation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='locations')
    department = models.ForeignKey(MedicalDepartment, null=True, blank=True, on_delete=models.PROTECT)
    unit_label = models.CharField(max_length=300, blank=True)
    address = models.CharField(max_length=500, blank=True)
    room = models.CharField(max_length=100, blank=True)
    appointment_hours = models.CharField(max_length=500, blank=True)
    opening_hours = models.CharField(max_length=500, blank=True)
    contact_ref = models.JSONField(null=True, blank=True)
    sources = models.JSONField(default=list, blank=True)
    variants = models.ManyToManyField(ServiceVariant, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order','id']

class ServiceExcelSource(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    original_name = models.CharField(max_length=255)
    source_file = models.FileField(storage=private_source_storage, upload_to='service-excel/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)


class ServiceExcelRow(models.Model):
    source = models.ForeignKey(ServiceExcelSource, on_delete=models.CASCADE, related_name='rows')
    ordinal = models.PositiveIntegerField()
    normalized_code = models.CharField(max_length=100)
    record = models.JSONField()

    class Meta:
        unique_together = [('source', 'ordinal')]
        indexes = [models.Index(fields=['source', 'normalized_code'])]


class ServicePublication(models.Model):
    """Frozen public service data."""
    service = models.OneToOneField(Service, on_delete=models.PROTECT, related_name='publication')
    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=200, unique=True, validators=[RegexValidator(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', 'Use a canonical URL segment.')])
    summary = models.CharField(max_length=1000, blank=True)
    manual_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    search_aliases = models.JSONField(default=list, blank=True)
    categories = models.JSONField(default=list, blank=True)
    source_revision = models.PositiveBigIntegerField()
    publication_version = models.PositiveBigIntegerField(default=1)
    published_at = models.DateTimeField()
    content = models.JSONField(default=empty_document)
    price_validity = models.JSONField(default=dict, blank=True)
    price_schema_version = models.PositiveSmallIntegerField(default=1)
    conditions = models.CharField(max_length=10, default='unknown', choices=[(x,x) for x in ('unknown','oms','paid','both')])
    service_type = models.CharField(max_length=12, null=True, blank=True, choices=[('medical', 'Медицинская'), ('nonmedical', 'Немедицинская')])
    published_nsi = models.ForeignKey('nsi.NsiMedicalService', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    published_code = models.CharField(max_length=100, blank=True)
    frozen_variants = models.JSONField(default=list, blank=True)
    locations = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['title', 'service_id']
        constraints = [models.CheckConstraint(condition=models.Q(source_revision__gte=1), name='service_publication_source_positive'),
                       models.CheckConstraint(condition=models.Q(publication_version__gte=1), name='service_publication_version_positive'),
                       models.CheckConstraint(condition=models.Q(slug__regex=r'^[a-z0-9]+(?:-[a-z0-9]+)*$'), name='service_publication_slug_canonical'),
                       models.CheckConstraint(condition=models.Q(price_schema_version__in=[1, 2]), name='service_public_price_schema_valid'),
                       models.CheckConstraint(condition=models.Q(conditions__in=['unknown','oms','paid','both']), name='service_public_conditions_valid'),
                       models.CheckConstraint(condition=(models.Q(service_type__isnull=True, published_nsi__isnull=True)
                           | models.Q(service_type__isnull=False, service_type='medical', published_nsi__isnull=False)
                           | models.Q(service_type__isnull=False, service_type='nonmedical', published_nsi__isnull=True)), name='service_public_type_nsi_valid'),
                       models.CheckConstraint(condition=(models.Q(price_schema_version=1) | models.Q(service_type__isnull=False)), name='service_public_v2_classified')]



class PriceRevisionSupersession(models.Model):
    previous = models.OneToOneField('pages.PriceListRevision', on_delete=models.PROTECT, related_name='supersession')
    next = models.OneToOneField('pages.PriceListRevision', on_delete=models.PROTECT, related_name='supersedes')
    effective_from = models.DateField()
    source_document = models.ForeignKey('pages.MediaAsset', on_delete=models.PROTECT, related_name='+')
    source_sha256 = models.CharField(max_length=64)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~models.Q(previous=models.F('next')), name='price_supersession_not_self'),
        ]


class ServicePriceLink(models.Model):
    """Draft link. Legacy JSON remains the active source until dual-write is implemented."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service = models.ForeignKey('pages.Service', on_delete=models.CASCADE, related_name='relational_price_links')
    position = models.ForeignKey('pages.PricePosition', on_delete=models.PROTECT, related_name='+')
    variants = models.ManyToManyField('pages.ServiceVariant', blank=True, related_name='+')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['service', 'position'], name='service_price_position_unique'),
        ]


class ServicePublicationPriceLink(models.Model):
    """Snapshot links never point to mutable draft variants."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    publication = models.ForeignKey('pages.ServicePublication', on_delete=models.CASCADE, related_name='relational_price_links')
    position = models.ForeignKey('pages.PricePosition', on_delete=models.PROTECT, related_name='+')
    frozen_variant_ids = models.JSONField(default=list, blank=True)
    frozen_variant_labels = models.JSONField(default=list, blank=True)
    slot = models.CharField(max_length=100, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['publication', 'position'], name='service_public_position_unique'),
        ]


class PriceImport(models.Model):
    """Private staging data. No public reader uses this table."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_file = models.FileField(storage=private_source_storage, upload_to='prices/%Y/%m/', max_length=500)
    checksum = models.CharField(max_length=64)
    source_type = models.CharField(max_length=16, choices=[('excel', 'Excel'), ('csv', 'CSV'), ('pdf', 'PDF'), ('scanned_pdf', 'Скан PDF')])
    status = models.CharField(max_length=16, default='uploaded', choices=[(x,x) for x in
        ('uploaded', 'processing', 'parsed', 'matched', 'review', 'verified', 'committed', 'failed', 'cancelled')])
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    # Historical import metadata only. New imports are independent of NSI.
    pinned_nsi_version = models.ForeignKey('nsi.NsiDictionaryVersion', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    base_revision = models.ForeignKey('pages.PriceListRevision', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    target_revision = models.OneToOneField('pages.PriceListRevision', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    import_revision = models.PositiveBigIntegerField(default=1)
    job_token = models.UUIDField(null=True, blank=True)
    lease_until = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)
    progress = models.PositiveSmallIntegerField(default=0)
    diagnostics = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(import_revision__gte=1), name='price_import_revision_positive'),
            models.CheckConstraint(condition=models.Q(progress__lte=100), name='price_import_progress_valid'),
            models.CheckConstraint(condition=models.Q(status__in=['uploaded', 'processing', 'parsed', 'matched', 'review', 'verified', 'committed', 'failed', 'cancelled']), name='price_import_status_valid'),
            models.CheckConstraint(condition=(~models.Q(status='committed') | models.Q(target_revision__isnull=False)), name='price_import_committed_target'),
        ]


class PriceImportRow(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    price_import = models.ForeignKey('pages.PriceImport', on_delete=models.CASCADE, related_name='rows')
    ordinal = models.PositiveIntegerField()
    source_sheet = models.CharField(max_length=255, blank=True)
    source_row = models.PositiveIntegerField(null=True, blank=True)
    source_page = models.PositiveIntegerField(null=True, blank=True)
    source_bbox = models.JSONField(null=True, blank=True)
    raw_code = models.TextField(blank=True)
    raw_title = models.TextField(blank=True)
    raw_amount = models.TextField(blank=True)
    raw_unit = models.TextField(blank=True)
    raw_group = models.TextField(blank=True)
    code = models.CharField(max_length=100, blank=True)
    title = models.CharField(max_length=500, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    unit = models.CharField(max_length=100, blank=True)
    service_type = models.CharField(max_length=12, null=True, blank=True, choices=[('medical', 'Медицинская'), ('nonmedical', 'Немедицинская')])
    candidate_nsi = models.ForeignKey('nsi.NsiMedicalService', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    selected_nsi = models.ForeignKey('nsi.NsiMedicalService', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    candidate_position = models.ForeignKey('pages.PricePosition', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    selected_position = models.ForeignKey('pages.PricePosition', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    flags = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=16, default='parsed', choices=[(x,x) for x in
        ('parsed', 'matched', 'review', 'verified', 'excluded', 'imported')])
    row_revision = models.PositiveBigIntegerField(default=1)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    verified_at = models.DateTimeField(null=True, blank=True)
    exclusion_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['ordinal']
        constraints = [
            models.UniqueConstraint(fields=['price_import', 'ordinal'], name='price_import_row_ordinal_unique'),
            models.CheckConstraint(condition=models.Q(row_revision__gte=1), name='price_import_row_revision_positive'),
            models.CheckConstraint(condition=models.Q(ordinal__gte=1), name='price_import_ordinal_positive'),
            models.CheckConstraint(condition=models.Q(amount__isnull=True) | models.Q(amount__gte=0), name='price_import_amount_nonnegative'),
            models.CheckConstraint(condition=models.Q(status__in=['parsed', 'matched', 'review', 'verified', 'excluded', 'imported']), name='price_import_row_status_valid'),
            models.CheckConstraint(condition=models.Q(service_type__isnull=True) | models.Q(service_type__in=['medical', 'nonmedical']), name='price_import_row_type_valid'),
            models.CheckConstraint(condition=(~models.Q(status__in=['verified', 'imported']) |
                (models.Q(verified_by__isnull=False, verified_at__isnull=False, amount__isnull=False)
                 & ~models.Q(title='')
                 & (models.Q(service_type__isnull=True, selected_nsi__isnull=True)
                    | (~models.Q(code='') & models.Q(service_type__isnull=False) &
                       (models.Q(service_type='medical', selected_nsi__isnull=False)
                        | models.Q(service_type='nonmedical', selected_nsi__isnull=True)))))), name='price_import_verified_row_valid'),
            models.CheckConstraint(condition=(~models.Q(status='excluded') | (~models.Q(exclusion_reason='') & models.Q(verified_by__isnull=False, verified_at__isnull=False))), name='price_import_exclusion_audited'),
        ]


class PaidServiceList(models.Model):
    """Compatibility metadata for the independent signed price list."""

    def read_section(self, section):
        meta = getattr(self, section)
        if meta is None:
            return None
        return {**meta, 'items': list(self.archive_rows.filter(section=section)
                                    .order_by('ordinal').values_list('record', flat=True))}

    def save_sections(self):
        from django.db import transaction
        with transaction.atomic():
            sections = {}
            for key in ('draft', 'published'):
                doc = getattr(self, key)
                if doc and 'items' in doc:
                    sections[key] = doc.pop('items')
            self.save()
            for key, items in sections.items():
                self.archive_rows.filter(section=key).delete()
                PriceArchiveRow.objects.bulk_create([
                    PriceArchiveRow(owner=self, section=key, ordinal=i, record=item)
                    for i, item in enumerate(items)], batch_size=400)

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    draft = models.JSONField(default=dict)
    published = models.JSONField(null=True, blank=True)
    catalog_published = models.JSONField(null=True, blank=True)
    revision = models.PositiveBigIntegerField(default=1)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name='paid_service_list_singleton')]

 
class CatalogCategory(models.Model):
    title = models.TextField()
    original = models.ForeignKey('self', null=True, on_delete=models.PROTECT)


class CatalogGroup(models.Model):
    original = models.ForeignKey('self', null=True, on_delete=models.PROTECT)
    category = models.ForeignKey(CatalogCategory, on_delete=models.PROTECT)
    title = models.TextField()


class CatalogEdition(models.Model):
    categories = models.ManyToManyField(CatalogCategory)
    groups = models.ManyToManyField(CatalogGroup)
    source = models.ForeignKey(PriceImport, null=True, on_delete=models.PROTECT)
    version = models.ForeignKey('nsi.NsiDictionaryVersion', null=True, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    revision = models.PositiveBigIntegerField(default=1)
    published_at = models.DateTimeField(null=True)
    source_revision = models.PositiveBigIntegerField(null=True)


class CatalogState(models.Model):
    draft = models.ForeignKey(CatalogEdition, null=True, on_delete=models.PROTECT, related_name='+')
    live = models.ForeignKey(CatalogEdition, null=True, on_delete=models.PROTECT, related_name='+')

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(pk=1), name='catalog_state_singleton'),
            models.CheckConstraint(condition=~models.Q(draft=models.F('live')), name='catalog_separate_publication'),
        ]


class CatalogEntry(models.Model):
    edition = models.ForeignKey(CatalogEdition, related_name='entries', on_delete=models.CASCADE)
    ordinal = models.PositiveIntegerField()
    origin = models.ForeignKey(PriceImportRow, null=True, on_delete=models.PROTECT)
    nsi = models.ForeignKey('nsi.NsiMedicalService', null=True, on_delete=models.PROTECT)
    kind = models.CharField(max_length=16)
    code = models.TextField(blank=True)
    title = models.TextField()
    price = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    group = models.ForeignKey(CatalogGroup, null=True, on_delete=models.PROTECT)
    legacy_key = models.TextField(blank=True)
    source_code = models.TextField(blank=True)
    manual = models.BooleanField(default=False)
    decision_note = models.TextField(blank=True)
    edited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')
    edited_at = models.DateTimeField(null=True)

    class Meta:
        unique_together = [('edition', 'ordinal'), ('edition', 'origin')]
        constraints = [
            models.CheckConstraint(name='catalog_price_nonnegative', condition=models.Q(price__isnull=True)|models.Q(price__gte=0)),
            models.CheckConstraint(name='catalog_entry_kind', condition=(
                models.Q(kind='legacy') |
                (models.Q(kind='manual', manual=True) & ~models.Q(title='')) |
                models.Q(kind__in=['excluded','deferred'], manual=True, group__isnull=True) |
                (models.Q(kind='local',manual=True,code='',nsi__isnull=True) & ~models.Q(title='')) |
                (models.Q(origin__isnull=False) & (
                    (models.Q(kind='local', code='', nsi__isnull=True, price__isnull=False) & ~models.Q(title='')) |
                    (models.Q(kind='matched', nsi__isnull=False, price__isnull=False) & ~models.Q(code='') & ~models.Q(title='')) |
                    models.Q(kind__in=['invalid', 'missing', 'ambiguous'], nsi__isnull=True, group__isnull=True)
                ))
            )),
        ]
        indexes = [models.Index(fields=['edition', 'kind', 'ordinal']),
                   models.Index(fields=['edition', 'group', 'ordinal'])]


class PriceArchiveRow(models.Model):
    owner = models.ForeignKey(PaidServiceList, on_delete=models.CASCADE, related_name='archive_rows')
    section = models.CharField(max_length=20)
    ordinal = models.PositiveIntegerField()
    record = models.JSONField()

    class Meta:
        unique_together = [('owner', 'section', 'ordinal')]
