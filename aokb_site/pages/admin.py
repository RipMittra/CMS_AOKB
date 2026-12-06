from django.contrib import admin, messages
from django.db import transaction
from .models import Page, MedicalCenter, MedicalDepartment
from .page_document import normalize_document


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
    list_display = (
        'title',
        'slug',
        'is_published',
        'created_at',
        'updated_at',
    )

    list_filter = ('is_published',)

    search_fields = ('title', 'slug')

    prepopulated_fields = {
        'slug': ('title',),
    }

    readonly_fields = ('created_at', 'updated_at')

    @admin.action(permissions=['change'], description='Опубликовать выбранные страницы')
    def publish_pages(self, request, queryset):
        try:
            with transaction.atomic():
                pages = list(queryset.select_for_update())
                for page in pages:
                    page.published_content = normalize_document(page.content)
                    page.is_published = True
                Page.objects.bulk_update(pages, ['published_content', 'is_published'])
        except ValueError as error:
            self.message_user(request, f'Публикация отменена. {error}', level=messages.ERROR)
        else:
            self.message_user(request, f'Опубликовано страниц: {len(pages)}')


class MedicalUnitReadOnlyAdmin(admin.ModelAdmin):
    actions = None
    list_display = ('title', 'slug', 'draft_revision', 'published_revision', 'source_checked_at')
    search_fields = ('title', 'slug')
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(MedicalCenter, MedicalUnitReadOnlyAdmin)
admin.site.register(MedicalDepartment, MedicalUnitReadOnlyAdmin)
