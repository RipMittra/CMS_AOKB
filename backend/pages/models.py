import uuid
from django.db import models
from django.core.validators import RegexValidator


def empty_document():
    return {'schemaVersion': 2, 'blocks': []}


class PriceListRevision(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=300)
    source_url = models.URLField(max_length=2048)
    valid_from = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', 'id']
        constraints = [models.CheckConstraint(condition=models.Q(valid_until__isnull=True) | models.Q(valid_until__gte=models.F('valid_from')), name='price_revision_dates')]


class PriceItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    revision = models.ForeignKey(PriceListRevision, on_delete=models.PROTECT, related_name='items')
    code = models.CharField(max_length=100, blank=True)
    title = models.CharField(max_length=500)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    unit = models.CharField(max_length=100, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']
        constraints = [models.CheckConstraint(condition=models.Q(amount__gte=0), name='price_amount_nonnegative')]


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
    summary = models.CharField(max_length=1000, blank=True)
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

class ServicePublication(models.Model):
    """Public read storage only; publishing commands are not exposed yet."""
    service = models.OneToOneField(Service, on_delete=models.PROTECT, related_name='publication')
    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=200, unique=True, validators=[RegexValidator(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', 'Use a canonical URL segment.')])
    summary = models.CharField(max_length=1000, blank=True)
    search_aliases = models.JSONField(default=list, blank=True)
    categories = models.JSONField(default=list, blank=True)
    source_revision = models.PositiveBigIntegerField()
    publication_version = models.PositiveBigIntegerField(default=1)
    published_at = models.DateTimeField()
    content = models.JSONField(default=empty_document)
    price_validity = models.JSONField(default=dict, blank=True)
    locations = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['title', 'service_id']
        constraints = [models.CheckConstraint(condition=models.Q(source_revision__gte=1), name='service_publication_source_positive'),
                       models.CheckConstraint(condition=models.Q(publication_version__gte=1), name='service_publication_version_positive'),
                       models.CheckConstraint(condition=models.Q(slug__regex=r'^[a-z0-9]+(?:-[a-z0-9]+)*$'), name='service_publication_slug_canonical')]
