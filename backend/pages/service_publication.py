"""Explicit publication commands and draft-free public detail."""
import copy
import re
from django.db import transaction
from django.utils import timezone
from rest_framework.response import Response
from .models import Service, ServicePublication, PagePublication, ServicePublicationPriceLink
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
            values=dict(title=service.title,slug=service.slug,summary=service.summary,manual_price=service.manual_price,search_aliases=copy.deepcopy(service.search_aliases),
                categories=groups,source_revision=service.draft_revision,publication_version=version+1,published_at=timezone.now(),
                is_active=True,content=review['preview'],price_validity=review['price_validity'],locations=review['locations'])
            # Classified publications get frozen relational links, never copied
            # from a later draft. Remove generated static prices from v2 content.
            dynamic=bool(service.service_type)
            values.update(price_schema_version=2 if dynamic else 1,conditions=service.conditions,
                          service_type=service.service_type,published_nsi=service.nsi,
                          published_code=service.nsi.code if service.nsi_id else '',
                          frozen_variants=copy.deepcopy(represent(service)['draft']['variants']))
            if dynamic:
                values['content']=copy.deepcopy(values['content'])
                values['content']['blocks']=[b for b in values['content']['blocks'] if b['id'] not in values['price_validity']]
                values['price_validity']={}
            publication,_=ServicePublication.objects.update_or_create(service=service,defaults=values)
            publication.relational_price_links.all().delete()
            if dynamic:
                ServicePublicationPriceLink.objects.bulk_create([
                    ServicePublicationPriceLink(publication=publication,position_id=link['position_id'],
                        frozen_variant_ids=link['variant_ids'],frozen_variant_labels=link['variant_labels'],
                        slot=link['slot'],order=index)
                    for index,link in enumerate(review['frozen_price_links'])
                ])
        elif pub and pub.is_active:
            pub.is_active=False;pub.publication_version+=1;pub.save(update_fields=['is_active','publication_version'])
        result=represent(service);complete(key,digest,result,200)
        return Response(result)


class ServiceUnpublish(ServicePublish):
    publish=False


class ServicePublishBatch(ServiceBase):
    """Publish the current saved service drafts in one explicit operation."""

    @transaction.atomic
    def post(self, request):
        require_editor(request.user)
        data=payload(request)
        obj(data, {'operation_id','ids'}, ['operation_id','ids'])
        operation=uuid_value(data['operation_id'],'operation_id')
        ids=data['ids']
        if not isinstance(ids,list) or not 1<=len(ids)<=100 or len(set(ids))!=len(ids):
            raise CmsError('validation_error','Выберите от одной до ста услуг.')
        selected=[uuid_value(value,'id') for value in ids]
        _,user=lock_site(request.user);require_editor(user)
        key,digest,old=replay(user,'POST','/api/cms/services/publish-batch/',operation,data)
        if old is not None:return Response(old)
        services=list(Service.objects.select_for_update().filter(pk__in=selected).select_related('nsi'))
        if len(services)!=len(selected):raise CmsError('service_not_found','Одна из выбранных услуг не найдена.',404)
        by_id={str(row.pk):row for row in services}
        prepared=[];issues=[]
        for service_id in selected:
            service=by_id[service_id]
            review=assess(service)
            failures=[row['message'] for row in review['checks'] if not row['ok']]
            pub=ServicePublication.objects.select_for_update().filter(service=service).first()
            if pub and pub.slug!=service.slug:failures.append('Адрес опубликованной услуги закреплён.')
            if PagePublication.objects.filter(path='/services/'+service.slug+'/').exists():failures.append('Адрес занят страницей CMS.')
            if failures:issues.append({'id':service_id,'title':service.title,'messages':failures})
            else:prepared.append((service,review,pub))
        if issues:
            raise CmsError('not_ready','Некоторые услуги пока нельзя опубликовать.',409,details={'issues':issues})
        for service,review,pub in prepared:
            version=pub.publication_version if pub else 0
            groups=[{'id':str(row.id),'title':row.title} for row in service.categories.order_by('order','title','id')]
            values=dict(title=service.title,slug=service.slug,summary=service.summary,manual_price=service.manual_price,
                search_aliases=copy.deepcopy(service.search_aliases),categories=groups,source_revision=service.draft_revision,
                publication_version=version+1,published_at=timezone.now(),is_active=True,
                content=copy.deepcopy(review['preview']),price_validity={},locations=review['locations'],
                price_schema_version=2,conditions=service.conditions,service_type=service.service_type,
                published_nsi=service.nsi,published_code=service.nsi.code if service.nsi_id else '',
                frozen_variants=copy.deepcopy(represent(service)['draft']['variants']))
            publication,_=ServicePublication.objects.update_or_create(service=service,defaults=values)
            publication.relational_price_links.all().delete()
            ServicePublicationPriceLink.objects.bulk_create([
                ServicePublicationPriceLink(publication=publication,position_id=link['position_id'],
                    frozen_variant_ids=link['variant_ids'],frozen_variant_labels=link['variant_labels'],
                    slot=link['slot'],order=index)
                for index,link in enumerate(review['frozen_price_links'])
            ])
        result={'published':len(prepared),'issues':[]}
        complete(key,digest,result,200)
        return Response(result)


def expired_price_blocks(publication, today):
    return {
        key for key, period in publication.price_validity.items()
        if today < period['from'] or (period.get('until') and today > period['until'])
    }


def public_service(slug):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug):raise CmsError('page_not_found','Услуга не найдена.',404)
    pub=ServicePublication.objects.filter(slug=slug,is_active=True).select_related('published_nsi').prefetch_related('relational_price_links').first()
    if pub is None or not pub.content.get('blocks'):raise CmsError('page_not_found','Услуга не найдена.',404)
    content=copy.deepcopy(pub.content)
    from .price_resolver import price_context, price_view, document_url
    revision,items,today=price_context([pub])
    prices,missing,live=price_view(pub,revision,items,today)
    content['blocks']=[node for node in content['blocks'] if node['id'] not in pub.price_validity or node['id'] in live]
    if pub.price_schema_version==2:
        for price in prices:
            content['blocks'].append({'id':price['id'],'type':'text','data':{'title':price['title'],'description':price['description']},'style':{},'responsive':{}})
        url=document_url(revision)
        if url and pub.conditions in ('paid','both'):
            content['blocks'].append({'id':'current-price-document','type':'button','data':{'text':'Утверждённый прейскурант','url':url},'style':{},'responsive':{}})
    if missing:
        content['blocks'].append({'id':'price-needs-review','type':'text','data':{'title':'Стоимость','description':'Стоимость требует уточнения. Обратитесь в контактную службу.'},'style':{},'responsive':{}})
    # Contact removal does not rewrite the snapshot, but obsolete links are not served.
    from .contact_link_helpers import contact_fragment, legacy_contact_fragment
    contacts=visible_contacts(PagePublication.objects.filter(path='/contacts/',is_active=True).first())
    targets = {'/contacts/#' + fragment(row['reference']['block_id'], row['reference']['entry_id'])
               for row in contacts for fragment in (contact_fragment, legacy_contact_fragment)}
    content['blocks']=[node for node in content['blocks'] if not (node['type']=='button' and node['data'].get('url','').startswith('/contacts/#') and node['data']['url'] not in targets)]
    if not ServicePublication.objects.filter(pk=pub.pk,is_active=True,publication_version=pub.publication_version).exists():
        raise CmsError('publication_changed','Публикация изменена. Повторите запрос.',503)
    return dict(id=str(pub.service_id),title=pub.title,path='/services/'+pub.slug+'/',content=content,seo_title=pub.title,
                seo_description=pub.summary,publication_version=pub.publication_version,published_at=pub.published_at.isoformat())
