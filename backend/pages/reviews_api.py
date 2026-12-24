from io import BytesIO

from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework.parsers import JSONParser
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle

from .cms_api import CmsAPIView
from .cms_service import CmsError, broad
from .models import PagePublication, ReviewSettings, VisitorReview


PAGE_SIZE = 20
Status = VisitorReview.Status
TRANSITIONS = {
    'publish': (Status.PENDING, Status.PUBLISHED),
    'reject': (Status.PENDING, Status.CLOSED),
    'withdraw': (Status.PUBLISHED, Status.CLOSED),
}

DEFAULT_PLACEMENT = '/about/reviews/'


def available_pages():
    return PagePublication.objects.filter(is_active=True, page__employee_record__isnull=True)


def public_settings():
    settings = ReviewSettings.objects.filter(pk=1).first()
    pages = available_pages()
    placement = pages.filter(page_id=settings.placement_id).first() if settings and settings.placement_id else None
    policy = (
        pages.filter(page_id=settings.policy_id).first()
        if settings and settings.policy_id else pages.filter(path='/policy/').first()
    )
    return {
        'placement': placement.path if placement else DEFAULT_PLACEMENT,
        'policy': {
            'path': policy.path,
            'reference': f'{policy.page_id}:{policy.publication_version}',
        } if policy and policy.content.get('blocks') else None,
    }


class PublicReviewSettings(CmsAPIView):
    authentication_classes = []

    def get(self, request):
        return Response(public_settings())


class CmsReviewSettings(CmsAPIView):
    parser_classes = [JSONParser]

    def get(self, request):
        require_moderator(request)
        settings = ReviewSettings.objects.filter(pk=1).first()
        pages = available_pages().exclude(path=DEFAULT_PLACEMENT).order_by('path')
        return Response({
            'placement': settings.placement_id if settings else None,
            'policy': settings.policy_id if settings else None,
            'pages': list(pages.values('page_id', 'title', 'path')),
        })

    def post(self, request):
        require_moderator(request)
        data = request.data
        if not isinstance(data, dict) or set(data) != {'placement', 'policy'}:
            raise CmsError('validation_error', 'Выберите страницы.')
        for value in data.values():
            if value is not None and (type(value) is not int or not 0 < value < 2**63 or not available_pages().exclude(path=DEFAULT_PLACEMENT).filter(page_id=value).exists()):
                raise CmsError('validation_error', 'Выберите опубликованную страницу.')
        if data['placement'] is not None and data['placement'] == data['policy']:
            raise CmsError('validation_error', 'Выберите отдельную страницу для политики.')
        ReviewSettings.objects.update_or_create(pk=1, defaults={
            'placement_id': data['placement'], 'policy_id': data['policy'],
        })
        return Response(public_settings())


def review_page(request, status, fields):
    before = request.query_params.get('before')
    reviews = VisitorReview.objects.filter(status=status)
    if before is not None:
        if not before.isascii() or not before.isdecimal() or len(before) > 19 or not 0 < int(before) < 2**63:
            raise CmsError('validation_error', 'Обновите список отзывов.')
        reviews = reviews.filter(pk__lt=int(before))
    rows = list(reviews.order_by('-pk').values('id', 'name', 'text', 'rating', *fields)[:PAGE_SIZE + 1])
    items = rows[:PAGE_SIZE]
    return Response({
        'items': items,
        'next': str(items[-1]['id']) if len(rows) > PAGE_SIZE else None,
    })


class ReviewSubmissionThrottle(SimpleRateThrottle):
    scope = 'visitor_review_submission'
    rate = '10/minute'

    def get_cache_key(self, request, view):
        if request.method != 'POST':
            return None
        # Proxy deployments can share this quota across visitors.
        return self.cache_format % {'scope': self.scope, 'ident': request.META.get('REMOTE_ADDR', '')}


class ReviewJSONParser(JSONParser):
    def parse(self, stream, media_type=None, parser_context=None):
        body = stream.read(40_001)
        if len(body) > 40_000:
            raise CmsError('request_too_large', 'Запрос слишком большой.', 413)
        return super().parse(BytesIO(body), media_type, parser_context)


@method_decorator(csrf_protect, name='dispatch')
class PublicReviews(CmsAPIView):
    authentication_classes = []
    parser_classes = [ReviewJSONParser]
    throttle_classes = [ReviewSubmissionThrottle]

    def get(self, request):
        return review_page(request, Status.PUBLISHED, ('moderated_at',))

    def post(self, request):
        data = request.data
        if not isinstance(data, dict) or set(data) - {'name', 'text', 'consent', 'rating', 'contact', 'policy_reference'}:
            raise CmsError('validation_error', 'Проверьте поля формы.')
        if data.get('consent') is not True:
            raise CmsError('validation_error', 'Подтвердите согласие на публикацию.')
        policy = public_settings()['policy']
        if not policy:
            raise CmsError('policy_unavailable', 'Приём отзывов недоступен до публикации политики.', 503)
        if data.get('policy_reference') != policy['reference']:
            raise CmsError('policy_changed', 'Откройте актуальную политику и подтвердите согласие.', 409)
        rating = data.get('rating')
        if 'rating' in data and (type(rating) is not int or not 1 <= rating <= 5):
            raise CmsError('validation_error', 'Выберите оценку от 1 до 5.')
        fields = {'rating': rating, 'policy_reference': policy['reference']}
        for field, limit in (('name', 80), ('text', 3000), ('contact', 160)):
            value = data.get(field, '')
            if not isinstance(value, str) or len(value) > limit or '\x00' in value or (field != 'contact' and not value.strip()):
                raise CmsError('validation_error', 'Проверьте имя, текст отзыва и контакт для обратной связи.')
            try:
                value.encode('utf-8')
            except UnicodeEncodeError:
                raise CmsError('validation_error', 'В отзыве есть недопустимые символы.') from None
            fields[field] = value.strip()
        VisitorReview.objects.create(**fields)
        return Response({'message': 'Отзыв отправлен на проверку.'}, status=201)


class CmsReviews(CmsAPIView):
    def get(self, request):
        require_moderator(request)
        status = request.query_params.get('status', Status.PENDING)
        if status not in Status.values:
            raise CmsError('validation_error', 'Выберите список отзывов.')
        return review_page(request, status, ('submitted_at', 'contact'))


def require_moderator(request):
    if not broad(request.user):
        raise CmsError('permission_denied', 'Раздел доступен редактору и администратору.', 403)


class ModerateReview(CmsAPIView):
    parser_classes = [ReviewJSONParser]

    def post(self, request, pk):
        require_moderator(request)
        action = request.data.get('action') if isinstance(request.data, dict) else None
        if not isinstance(action, str) or action not in TRANSITIONS:
            raise CmsError('validation_error', 'Выберите действие с отзывом.')
        if not 0 < pk < 2**63:
            raise CmsError('not_found', 'Отзыв не найден.', 404)
        previous, destination = TRANSITIONS[action]
        changed = VisitorReview.objects.filter(pk=pk, status=previous).update(
            status=destination, moderated_at=timezone.now(), moderated_by=request.user,
        )
        if not changed:
            raise CmsError('review_conflict', 'Отзыв уже обработан. Обновите список.', 409)
        return Response(status=204)
