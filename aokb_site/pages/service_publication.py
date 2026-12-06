"""Explicit publication commands and draft-free public detail."""
import copy
import re
from zoneinfo import ZoneInfo
from django.db import transaction
from django.utils import timezone
from rest_framework.response import Response
from .models import Service, ServicePublication, PagePublication
from .services_api import ServiceBase, payload, replay, complete, represent
from .service_validation import obj
from .cms_service import lock_site, uuid_value, CmsError
from .medical_units_api import require_editor
from .service_readiness import assess, visible_contacts


class ServicePublish(ServiceBase):
    publish=True

    @transaction.atomic
    def post(self,request,pk):
        require_editor(request.user);data=payload(request)
        fields={'operation_id','expected_publication_version'}
        if self.publish:fields|={'expected_revision','review_fingerprint'}
        obj(data,fields,fields)
        for field in fields-{'operation_id','review_fingerprint'}:
            if type(data[field]) is not int or data[field]<0:raise ValueError('Некорректная версия.')
        operation=uuid_value(data['operation_id'],'operation_id')
        _,user=lock_site(request.user);require_editor(user)
        resource='/api/cms/services/'+str(pk)+('/publish/' if self.publish else '/unpublish/')
        key,digest,old=replay(user,'POST',resource,operation,data)
        if old is not None:return Response(old)
        service=Service.objects.select_for_update().filter(pk=pk).first()
        if service is None:raise CmsError('service_not_found','Услуга не найдена.',404)
        pub=ServicePublication.objects.select_for_update().filter(service=service).first()
        version=pub.publication_version if pub else 0
        if version!=data['expected_publication_version']:raise CmsError('publication_conflict','Публикация изменена. Обновите услугу.',409)
        if self.publish:
            if service.draft_revision!=data['expected_revision']:raise CmsError('revision_conflict','Черновик изменён. Повторите проверку.',409)
            review=assess(service)
            if not review['checks_passed']:raise CmsError('not_ready','Заполните сведения и повторите проверку.',409)
            if data['review_fingerprint']!=review['review_fingerprint']:raise CmsError('review_changed','Связанные сведения изменились. Повторите проверку и предпросмотр.',409)
            if PagePublication.objects.filter(path='/services/'+service.slug+'/').exists():raise CmsError('path_conflict','Адрес занят страницей CMS.',409)
            if pub and pub.slug!=service.slug:raise CmsError('path_locked','Адрес услуги закреплён.',409)
            groups=[{'id':str(row.id),'title':row.title} for row in service.categories.order_by('order','title','id')]
            values=dict(title=service.title,slug=service.slug,summary=service.summary,search_aliases=copy.deepcopy(service.search_aliases),
                categories=groups,source_revision=service.draft_revision,publication_version=version+1,published_at=timezone.now(),
                is_active=True,content=review['preview'],price_validity=review['price_validity'],locations=review['locations'])
            ServicePublication.objects.update_or_create(service=service,defaults=values)
        elif pub and pub.is_active:
            pub.is_active=False;pub.publication_version+=1;pub.save(update_fields=['is_active','publication_version'])
        result=represent(service);complete(key,digest,result,200)
        return Response(result)


class ServiceUnpublish(ServicePublish):
    publish=False


def expired_price_blocks(publication, today):
    return {
        key for key, period in publication.price_validity.items()
        if today < period['from'] or (period.get('until') and today > period['until'])
    }


def public_service(slug):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug):raise CmsError('page_not_found','Услуга не найдена.',404)
    pub=ServicePublication.objects.filter(slug=slug,is_active=True).first()
    if pub is None or not pub.content.get('blocks'):raise CmsError('page_not_found','Услуга не найдена.',404)
    content=copy.deepcopy(pub.content)
    today=timezone.localdate(timezone=ZoneInfo('Asia/Yakutsk')).isoformat()
    expired=expired_price_blocks(pub, today)
    content['blocks']=[node for node in content['blocks'] if node['id'] not in expired]
    if expired:content['blocks'].append({'id':'price-needs-review','type':'text','data':{'title':'Стоимость','description':'Стоимость требует уточнения. Обратитесь в контактную службу.'},'style':{},'responsive':{}})
    # Contact removal does not rewrite the snapshot, but obsolete links are not served.
    from .contact_link_helpers import contact_fragment
    contacts=visible_contacts(PagePublication.objects.filter(path='/contacts/',is_active=True).first())
    targets={'/contacts/#'+contact_fragment(row['reference']['block_id'],row['reference']['entry_id']) for row in contacts}
    content['blocks']=[node for node in content['blocks'] if not (node['type']=='button' and node['data'].get('url','').startswith('/contacts/#') and node['data']['url'] not in targets)]
    return dict(id=str(pub.service_id),title=pub.title,path='/services/'+pub.slug+'/',content=content,seo_title=pub.title,
                seo_description=pub.summary,publication_version=pub.publication_version,published_at=pub.published_at.isoformat())
