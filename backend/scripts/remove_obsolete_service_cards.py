"""Remove the obsolete service cards after publishing the independent full list."""

from django.db import transaction

from pages.models import PaidServiceList, Service, ServicePublication


with transaction.atomic():
    published = PaidServiceList.objects.get(pk=1).catalog_published or {}
    if len(published.get('items', [])) != 1438:
        raise RuntimeError('The full service list has not been published')
    count = Service.objects.count()
    if count != 34:
        raise RuntimeError(f'Unexpected obsolete card count: {count}')
    old_publications = ServicePublication.objects.count()
    ServicePublication.objects.all().delete()
    Service.objects.all().delete()
    print(f'Removed {count} obsolete cards and {old_publications} old publications')
