from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Count, Q
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from pages.cms_api import CmsAPIView
from pages.cms_service import CmsError, roles
from .models import NsiDictionaryVersion, NsiMedicalService, NsiVersionMatch
from .repository import active_dictionary, search, represent
from .services.parser import OID, NAME, MAX_UPLOAD, NsiError, version_key
from .services.importer import stage
from .services.comparison import preview, activate, review_match
from .services.client import NsiClient


def require_access(user, write=False):
    if not roles(user) & ({'Administrator'} if write else {'Administrator', 'Editor'}):
        raise CmsError('permission_denied', 'Недостаточно прав для работы с НСИ.', 403)


def pagination(request):
    try:
        limit = int(request.query_params.get('limit', '50'))
        offset = int(request.query_params.get('offset', '0'))
    except ValueError:
        raise NsiError('Некорректная пагинация.')
    if not 1 <= limit <= 100 or not 0 <= offset <= 10000000:
        raise NsiError('Некорректная пагинация.')
    return limit, offset


def page(qs, request, serializer):
    limit, offset = pagination(request)
    total = qs.count()
    return dict(items=[serializer(row) for row in qs[offset:offset+limit]], total=total,
                next_offset=offset+limit if offset+limit < total else None)


def version_data(v):
    return dict(id=v.pk, version=v.version, status=v.status, imported_at=v.imported_at,
                checksum=v.checksum)


def target(pk):
    return NsiDictionaryVersion.objects.get(pk=pk, dictionary__oid=OID)


def dictionary_id(pk):
    d = active_dictionary()
    if not d or d.pk != pk:
        raise CmsError('not_found', 'Справочник не найден.', 404)
    return d


class NsiView(CmsAPIView):
    def handle_exception(self, exc):
        if isinstance(exc, (NsiError, ValidationError)):
            exc = CmsError('nsi_validation', str(exc), 400)
        elif isinstance(exc, (NsiDictionaryVersion.DoesNotExist, NsiMedicalService.DoesNotExist,
                              NsiVersionMatch.DoesNotExist)):
            exc = CmsError('not_found', 'Запись НСИ не найдена.', 404)
        elif isinstance(exc, IntegrityError):
            exc = CmsError('write_conflict', 'Конфликт данных. Обновите сведения.', 409)
        return super().handle_exception(exc)


class Dictionaries(NsiView):
    def get(self, request):
        require_access(request.user)
        d = active_dictionary()
        v = d.active_version if d else None
        stats = v.medical_services.aggregate(total=Count('pk'),
            selectable=Count('pk', filter=Q(is_active=True) & ~Q(normalized_code=''))) if v else {'total': 0, 'selectable': 0}
        return Response({'items': [dict(id=d.pk if d else None, oid=OID, name=NAME,
            active_version=version_data(v) if v else None, **stats)]})


class MedicalServices(NsiView):
    def get(self, request):
        require_access(request.user)
        q = request.query_params.get('q', '').strip()
        status = request.query_params.get('status', 'selectable')
        if len(q) > 200 or status not in ('selectable', 'inactive', 'all'):
            raise NsiError('Некорректные параметры поиска.')
        # One captured version for results and metadata.
        d = active_dictionary()
        result = page(search(q, status, dictionary=d), request, represent)
        result['dictionary_version'] = d.active_version.version if d and d.active_version_id else None
        return Response(result)


class MedicalDetail(NsiView):
    def get(self, request, pk):
        require_access(request.user)
        row = NsiMedicalService.objects.get(pk=pk, version__dictionary__oid=OID)
        from .repository import resolve_current
        current = resolve_current(row)
        return Response({**represent(row), 'current_id': current.pk if current else None,
                         'version': row.version.version, 'selectable': bool(current and current.pk == row.pk)})


class Versions(NsiView):
    def get(self, request, pk):
        require_access(request.user)
        return Response(page(dictionary_id(pk).versions.order_by('-imported_at', '-pk'), request, version_data))


class Import(NsiView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        require_access(request.user, True)
        file = request.FILES.get('file')
        if not file or file.size > MAX_UPLOAD or len(request.FILES) != 1:
            raise NsiError('Выберите один CSV или ZIP размером до 10 МиБ.')
        version = request.data.get('version')
        v, stats, created = stage(file.read(MAX_UPLOAD+1), file.name, request.data.get('oid'), version, request.user)
        return Response({**version_data(v), **stats, 'created': created}, status=201 if created else 200)


class Comparison(NsiView):
    def get(self, request, pk):
        require_access(request.user, True)
        return Response(preview(target(pk)))


class Activate(NsiView):
    def post(self, request, pk):
        require_access(request.user, True)
        target(pk)
        if not isinstance(request.data, dict):
            raise NsiError('Некорректный запрос.')
        if 'expected_active_version_id' not in request.data or request.data.get('confirmed') is not True:
            raise NsiError('Подтвердите проверку версии и отчёта.')
        expected = request.data['expected_active_version_id']
        if expected is not None and type(expected) is not int:
            raise NsiError('Некорректная версия.')
        return Response(version_data(activate(pk, expected)))


class CheckUpdate(NsiView):
    def post(self, request):
        require_access(request.user, True)
        version = NsiClient().latest()
        d = active_dictionary()
        return Response(dict(version=version, active_version=d.active_version.version if d and d.active_version_id else None,
                             already_imported=bool(d and d.versions.filter(version=version).exists()),
                             newer=not d or not d.active_version_id or version_key(version)>version_key(d.active_version.version)))


class Download(NsiView):
    def post(self, request):
        require_access(request.user, True)
        client = NsiClient()
        if not isinstance(request.data, dict):
            raise NsiError('Некорректный запрос.')
        version = request.data.get('version')
        if version != client.latest():
            raise NsiError('Версия на федеральном портале изменилась. Повторите проверку.')
        d = active_dictionary()
        if d and d.active_version_id and version_key(version) <= version_key(d.active_version.version):
            raise NsiError('Более новой версии нет.')
        data, filename = client.download(version)
        v, stats, created = stage(data, filename, OID, version, request.user)
        return Response({**version_data(v), **stats, 'created': created}, status=201 if created else 200)


def match_data(match):
    return dict(id=match.pk, state=match.state, old=represent(match.old_record),
                candidate=represent(match.new_record) if match.new_record else None, reason=match.reason,
                checked_at=match.checked_at)


class Matches(NsiView):
    def get(self, request, pk):
        require_access(request.user, True)
        v = target(pk)
        qs = NsiVersionMatch.objects.filter(target_version=v).select_related('old_record', 'new_record')
        state = request.query_params.get('state', 'pending')
        if state == 'pending':
            qs = qs.filter(state__in=['review', 'missing'])
        elif state != 'all':
            raise NsiError('Некорректный фильтр.')
        return Response(page(qs.order_by('pk'), request, match_data))


class MatchReview(NsiView):
    def post(self, request, pk):
        require_access(request.user, True)
        if not NsiVersionMatch.objects.filter(pk=pk, target_version__dictionary__oid=OID).exists():
            raise CmsError('not_found', 'Соответствие не найдено.', 404)
        if not isinstance(request.data, dict):
            raise NsiError('Некорректный запрос.')
        candidate = request.data.get('candidate_id')
        if candidate is not None and (type(candidate) is not int or not 1 <= candidate <= 9223372036854775807):
            raise NsiError('Некорректный идентификатор.')
        return Response(match_data(review_match(pk, request.data.get('action'), candidate,
                                                request.data.get('reason'), request.user)))
