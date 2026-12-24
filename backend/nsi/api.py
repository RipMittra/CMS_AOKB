from django.core.exceptions import ValidationError
from django.db import IntegrityError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from pages.cms_api import CmsAPIView
from pages.cms_service import CmsError, roles
from .models import NsiDictionaryVersion, NsiMedicalService, NsiVersionMatch
from .repository import dictionary, search, represent, selected_version, available
from .services.parser import OID, NAME, MAX_UPLOAD, NsiError, version_key
from .services.importer import stage
from .services.comparison import preview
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
    d = dictionary()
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
        d = dictionary()
        versions = available().order_by('-imported_at','-pk')
        return Response({'items':[dict(id=d.pk if d else None, oid=OID, name=NAME,
                                      versions=[version_data(v) for v in versions])]})

    
class MedicalServices(NsiView):
    def get(self, request):
        require_access(request.user)
        q = request.query_params.get('q', '').strip()
        status = request.query_params.get('status', 'selectable')
        if len(q) > 200 or status not in ('selectable', 'inactive', 'all'):
            raise NsiError('Некорректные параметры поиска.')
        version = selected_version(request.query_params.get('version'))
        result = page(search(q, status, version=version), request, represent)
        result['dictionary_version'] = version.version if version else None
        return Response(result)


class MedicalDetail(NsiView):
    def get(self, request, pk):
        require_access(request.user)
        row = NsiMedicalService.objects.get(pk=pk, version__dictionary__oid=OID)
        from .repository import resolve_record
        current = resolve_record(row)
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
        source = selected_version(request.query_params.get('source'))
        other = selected_version(pk)
        if not source or source == other:
            raise NsiError('Выберите две разные редакции НСИ.')
        return Response(preview(source, other))


class CheckUpdate(NsiView):
    def post(self, request):
        require_access(request.user, True)
        version = NsiClient().latest()
        versions = list(available().values_list('version', flat=True))
        return Response(dict(version=version, already_imported=version in versions,
                             newer=all(version_key(version)>version_key(v) for v in versions)))


class Download(NsiView):
    def post(self, request):
        require_access(request.user, True)
        client = NsiClient()
        if not isinstance(request.data, dict):
            raise NsiError('Некорректный запрос.')
        version = request.data.get('version')
        if version != client.latest():
            raise NsiError('Версия на федеральном портале изменилась. Повторите проверку.')
        data, filename = client.download(version)
        v, stats, created = stage(data, filename, OID, version, request.user)
        return Response({**version_data(v), **stats, 'created': created}, status=201 if created else 200)


