from rest_framework.views import APIView
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied, ParseError, UnsupportedMediaType
from rest_framework.response import Response
from django.db import transaction
from .cms_service import CmsError, read_draft, write_draft, change_publication, resolve_public_page, public_data
from .models import ContactDirectory, PagePublication
from .contact_directory import contact_directory_sources, published_contact_block
from .cms_service import broad
from .page_document import normalize_document
from .cms_service import list_drafts, allowed_parents, set_home_page, list_link_options


class CmsSessionAuthentication(SessionAuthentication):
    def enforce_csrf(self, request):
        try:
            super().enforce_csrf(request)
        except PermissionDenied:
            raise CmsError('csrf_failed', 'Проверка CSRF не пройдена.', 403)


class CmsAPIView(APIView):
    authentication_classes = [CmsSessionAuthentication]
    permission_classes = []

    def handle_exception(self, exc):
        if isinstance(exc, (ParseError, UnsupportedMediaType)):
            exc = CmsError('validation_error', 'Некорректный JSON-запрос.')
        if isinstance(exc, CmsError):
            response = Response({'error':{'code':exc.code,'message':exc.message,'details':exc.details}},status=exc.status)
            if exc.code == 'operation_in_progress':
                response['Retry-After'] = '2'
            return response
        return super().handle_exception(exc)

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request,response,*args,**kwargs)
        response['Cache-Control'] = 'private, no-store'
        from django.utils.cache import patch_vary_headers
        patch_vary_headers(response, ['Cookie'])
        return response


class PublicContactDirectory(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        block = published_contact_block()
        response = Response({'blocks': [block] if block else [], 'schemaVersion': 2})
        response['Cache-Control'] = 'no-store'
        return response


class CmsContactDirectory(CmsAPIView):
    def get(self, request):
        if not broad(request.user):
            raise CmsError('permission_denied', 'Раздел доступен редактору и администратору.', 403)
        directory = ContactDirectory.objects.filter(pk=1).first()
        if directory is not None:
            draft, published = directory.draft_block, directory.published_block
        else:
            draft, published = contact_directory_sources()
        return Response({
            'draft': draft if draft is not None else published,
            'revision': directory.revision if directory else 0,
            'has_publication': published is not None,
            'has_changes': draft != published,
        })

    @transaction.atomic
    def post(self, request):
        if not broad(request.user):
            raise CmsError('permission_denied', 'Раздел доступен редактору и администратору.', 403)
        payload = request.data
        if (not isinstance(payload, dict) or type(payload.get('revision')) is not int
                or payload.get('action') not in ('save', 'publish')):
            raise CmsError('validation_error', 'Выберите сохранение или публикацию контактов.')
        draft, published = contact_directory_sources()
        directory, _ = ContactDirectory.objects.select_for_update().get_or_create(
            pk=1, defaults={'revision': 0, 'draft_block': draft or published},
        )
        if payload['revision'] != directory.revision:
            raise CmsError('revision_conflict', 'Список изменился. Откройте актуальную версию.', 409)
        block = directory.draft_block
        if block is None:
            raise CmsError('validation_error', 'Сначала добавьте основной справочник на страницу «Контакты».')
        if payload['action'] == 'save':
            data = payload.get('data')
            if not isinstance(data, dict):
                raise CmsError('validation_error', 'Некорректные данные контактов.')
            try:
                directory.draft_block = normalize_document({
                    'schemaVersion': 2, 'blocks': [{**block, 'data': {**data, 'siteContacts': True}}],
                })['blocks'][0]
            except ValueError as exc:
                raise CmsError('validation_error', 'Проверьте поля и идентификаторы контактов.') from exc
        else:
            if (not directory.revision or (published and published['id'] != block['id'])
                    or not PagePublication.objects.filter(path='/contacts/', is_active=True).exists()):
                raise CmsError('validation_error', 'Сохраните справочник и опубликуйте страницу с этим блоком.')
            directory.published_block = block
        directory.revision += 1
        directory.save(update_fields=['draft_block', 'published_block', 'revision'])
        return self.get(request)


class CmsPages(CmsAPIView):
    def get(self, request):
        return Response(list_drafts(request.user))

    def post(self, request):
        result, status, replay = write_draft(request.user, request.data)
        response = Response(result,status=status)
        if replay:
            response['Idempotency-Replayed'] = 'true'
        return response


class CmsPage(CmsAPIView):
    def delete(self, request, pk):
        from .cms_service import delete_page
        delete_page(request.user, pk, request.data)
        return Response(status=204)

    def get(self, request, pk):
        return Response(read_draft(request.user,pk))

    def patch(self, request, pk):
        result, status, replay = write_draft(request.user,request.data,pk)
        response = Response(result,status=status)
        if replay:
            response['Idempotency-Replayed'] = 'true'
        return response


class CmsAllowedParents(CmsAPIView):
    def get(self, request):
        return Response(allowed_parents(request.user))


class CmsLinkOptions(CmsAPIView):
    def get(self, request):
        return Response(list_link_options(request.user))


class CmsPublish(CmsAPIView):
    publish = True

    def post(self, request, pk):
        result, replay = change_publication(request.user,pk,request.data,self.publish)
        response = Response(result)
        if replay:
            response['Idempotency-Replayed'] = 'true'
        return response


class CmsUnpublish(CmsPublish):
    publish = False


class CmsSetHome(CmsAPIView):
    def post(self,request,pk):
        result,replay=set_home_page(request.user,pk,request.data)
        response=Response(result)
        if replay: response['Idempotency-Replayed']='true'
        return response


class PublicResolve(CmsAPIView):
    authentication_classes = []

    def get(self, request):
        return Response(resolve_public_page(request.query_params.get('path')))


class PublicLegacyPages(PublicResolve):
    def get(self, request, slug=None):
        snapshots = PagePublication.objects.filter(is_active=True, page__employee_record__isnull=True).order_by('pk')
        if slug is not None:
            snapshots = [p for p in snapshots if p.path.rstrip('/').split('/')[-1] == slug]
            if not snapshots:
                raise CmsError('page_not_found','Страница не найдена.',404)
            if len(snapshots)>1:
                raise CmsError('ambiguous_legacy_slug','Используйте полный путь страницы.',409)
        def legacy(pub):
            return {**public_data(pub),'slug':pub.path.rstrip('/').split('/')[-1],
                    'is_published':True,'created_at':pub.published_at.isoformat(),'updated_at':pub.published_at.isoformat()}
        return Response(legacy(snapshots[0]) if slug is not None else [legacy(p) for p in snapshots])
