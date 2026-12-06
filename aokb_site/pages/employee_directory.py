"""Published specialist pages supply reusable employee cards."""
from rest_framework.response import Response

from .cms_api import CmsAPIView
from .cms_service import CmsError, roles
from .medical_units_api import require_editor
from .models import Page, PagePublication


def profile_card(document):
    for block in document.get('blocks', []):
        if block.get('type') != 'employees' or block.get('hidden'):
            continue
        candidates = block.get('data', {}).get('items', [])
        if len(candidates) == 1 and candidates[0].get('name', '').strip():
            return candidates[0]


class EmployeeDirectory(CmsAPIView):
    def get(self, request):
        roles(request.user)
        term = request.query_params.get('q', '').strip().casefold()[:200]
        offset = request.query_params.get('offset', '0')
        if not offset.isascii() or not offset.isdecimal() or len(offset) > 5:
            raise CmsError('validation_error', 'Некорректная страница списка специалистов.')
        remaining = int(offset)
        management = request.query_params.get('management') == 'true'
        if management:
            require_editor(request.user)
        items = []
        profiles = Page.objects.filter(
            parent__slug='specialists', parent__parent__isnull=True,
        ).select_related('publication').defer('publication__content').order_by('title', 'pk') if management else PagePublication.objects.filter(
            is_active=True, path__regex=r'^/specialists/[a-z0-9]+(-[a-z0-9]+)*/$',
        ).order_by('title', 'pk')
        for profile in profiles.iterator(chunk_size=100):
            employee = profile_card(profile.content)
            if employee is None or term not in ' '.join(
                employee.get(key, '') for key in ('name', 'position', 'department')
            ).casefold():
                continue
            if remaining:
                remaining -= 1
                continue
            publication = getattr(profile, 'publication', None) if management else profile
            page_id = profile.pk if management else profile.page_id
            card = {key: employee.get(key, '') for key in ('name', 'position', 'department', 'imageUrl')}
            card.update(id=f'profile-{page_id}', pageId=page_id,
                        linkUrl=publication.path if publication and publication.is_active else '')
            if management:
                card['state'] = ('Черновик' if publication is None else 'Снят с сайта' if not publication.is_active
                                 else 'На сайте · есть правки' if profile.draft_revision != publication.source_revision
                                 else 'На сайте')
            items.append(card)
            if len(items) > 50:
                break
        return Response({'items': items[:50], 'next_offset': int(offset) + 50 if len(items)>50 else None})
