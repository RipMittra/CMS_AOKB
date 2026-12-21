"""Draft nomenclature reconciliation and explicitly published price snapshots."""
import copy
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from .cms_api import CmsAPIView
from .cms_service import CmsError, broad
from .models import PaidServiceList
from nsi.models import NsiMedicalService, NsiDictionaryVersion
from nsi.services.parser import normalize_code

def title_key(value):
    return ' '.join(value.casefold().replace('ё','е').split())

def reconcile(rows, version):
    by_code=defaultdict(list)
    for row in NsiMedicalService.objects.filter(version=version,is_active=True).iterator():
        by_code[row.normalized_code].append(row)
    counts=Counter(normalize_code(str(r.get('code',''))) for r in rows)
    result=[]
    for row in rows:
        row=copy.deepcopy(row);code=normalize_code(row.get('code',''));candidates=by_code.get(code,[])
        flags=[]
        if not code:flags.append('missing_code')
        elif not candidates:flags.append('code_not_found')
        elif len(candidates)>1:flags.append('ambiguous_nsi_code')
        if code and counts[code]>1:flags.append('duplicate_tariff_code')
        exact=len(candidates)==1 and title_key(candidates[0].name)==title_key(row['title'])
        if candidates and not exact:flags.append('name_mismatch')
        if row.get('recognition_note'):flags.append('source_recognition_review')
        if not row.get('group'):flags.append('missing_group')
        try:
            value=Decimal(str(row.get('amount','')))
            if not value.is_finite() or value<0 or value>=Decimal('10000000000'):raise ValueError()
            row['amount']=format(value.quantize(Decimal('.01')),'f')
        except (InvalidOperation,ValueError):flags.append('invalid_amount');row['amount']=''
        row.update(nsi_id=candidates[0].pk if exact else None,nsi_name=candidates[0].name if exact else '',flags=flags,
                   decision='include' if exact and not flags else 'pending',reason='',reviewed=False)
        result.append(row)
    return result

def editor(user):
    if not broad(user):raise CmsError('permission_denied','Раздел доступен редактору и администратору.',403)

class PaidServiceWorkspace(CmsAPIView):
    def get(self,request):
        editor(request.user)
        row=PaidServiceList.objects.filter(pk=1).first()
        draft=copy.deepcopy(row.draft) if row else {}
        draft['nsi_version_validated']=NsiDictionaryVersion.objects.filter(pk=draft.get('nsi_version'),status='validated').exists()
        return Response(dict(revision=row.revision if row else 0,draft=draft,has_publication=bool(row and row.published)))

    @transaction.atomic
    def post(self,request):
        editor(request.user)
        from .price_workspace_api import access
        access(request.user,write=True)
        data=request.data
        if not isinstance(data,dict):raise CmsError('validation_error','Некорректный запрос.')
        row,_=PaidServiceList.objects.select_for_update().get_or_create(pk=1)
        if type(data.get('expected_revision')) is not int or data['expected_revision']!=row.revision:
            raise CmsError('revision_conflict','Список изменился. Откройте актуальный черновик.',409)
        draft=copy.deepcopy(row.draft);action=data.get('action')
        if action=='metadata':
            for key in ('valid_from','checked_on'):
                value=data.get(key,'')
                if value:
                    try:date.fromisoformat(value)
                    except (ValueError,TypeError):raise CmsError('validation_error','Укажите дату в формате ГГГГ-ММ-ДД.')
                draft[key]=value
            note=data.get('approval_note','')
            if not isinstance(note,str) or len(note)>2000:raise CmsError('validation_error','Укажите реквизиты утверждения.')
            draft['approval_note']=note
        elif action in ('review','review_batch'):
            from .paid_service_review import apply_review
            apply_review(draft,data,request.user)
        elif action=='publish':
            items=draft.get('items',[])
            if not items or any(x.get('decision')=='pending' for x in items):
                raise CmsError('review_required','Для каждой спорной позиции требуется отдельное решение.')
            included=[x for x in items if x['decision']=='include']
            if not included or any(x.get('flags') and not x.get('reviewed') for x in included):
                raise CmsError('review_required','Подтвердите спорные строки.')
            version=NsiDictionaryVersion.objects.filter(pk=draft.get('nsi_version'),status='validated').first()
            if not version:raise CmsError('review_required','Версия НСИ ещё не принята в рабочем справочнике.')
            if not draft.get('valid_from') or not draft.get('checked_on') or not draft.get('approval_note','').strip() or data.get('verified') is not True:
                raise CmsError('review_required','Подтвердите даты, реквизиты и сверку прейскуранта с документом.')
            today=timezone.localdate()
            if date.fromisoformat(draft['valid_from'])>today or date.fromisoformat(draft['checked_on'])>today:
                raise CmsError('validation_error','Нельзя публиковать будущую дату действия или сверки.')
            ids={x['nsi_id'] for x in included}
            if NsiMedicalService.objects.filter(pk__in=ids,version=version,is_active=True).count()!=len(ids):
                raise CmsError('review_required','Состав НСИ изменился; повторите сопоставление.')
            frozen=copy.deepcopy(draft);frozen['items']=included;frozen['published_at']=timezone.now().isoformat()
            row.published=frozen
        else:raise CmsError('validation_error','Неизвестное действие.')
        row.draft=draft;row.revision+=1;row.save()
        response_draft=copy.deepcopy(row.draft)
        response_draft['nsi_version_validated']=NsiDictionaryVersion.objects.filter(pk=response_draft.get('nsi_version'),status='validated').exists()
        return Response(dict(revision=row.revision,draft=response_draft,has_publication=bool(row.published)))

class PaidServiceCatalog(CmsAPIView):
    def get(self,request):
        editor(request.user)
        row=PaidServiceList.objects.filter(pk=1).first()
        items=row.draft.get('items',[]) if row else []
        groups={}
        for item in items:
            name=str(item.get('group','')).split('/')[0].strip() or 'Другие услуги'
            groups[name]=groups.get(name,0)+1
        return Response({'revision':row.revision if row else 0,'count':len(items),
            'groups':[{'title':name,'count':count} for name,count in sorted(groups.items())],
            'published_revision':(row.catalog_published or {}).get('source_revision') if row else None,
            'published_count':len((row.catalog_published or {}).get('items',[])) if row else 0})

    @transaction.atomic
    def post(self,request):
        editor(request.user)
        data=request.data
        if not isinstance(data,dict) or set(data)!={'expected_revision'} or type(data['expected_revision']) is not int:
            raise CmsError('validation_error','Обновите список перед публикацией.')
        row=PaidServiceList.objects.select_for_update().filter(pk=1).first()
        if not row or row.revision!=data['expected_revision']:
            raise CmsError('revision_conflict','Список изменился. Обновите его перед публикацией.',409)
        source=row.draft.get('items',[])
        if not source:raise CmsError('validation_error','Список услуг пуст.')
        published=[]
        for item in source:
            title=str(item.get('title','')).strip()
            if not title:raise CmsError('validation_error','В списке есть услуга без названия.')
            parts=[part.strip() for part in str(item.get('group','')).split('/') if part.strip()]
            flags=set(item.get('flags',[]))
            price=(item.get('amount') if item.get('nsi_id') and flags<={'source_recognition_review'} else None)
            published.append({'id':item['id'],'code':item.get('code',''),'title':title,
                'group':parts[0] if parts else 'Другие услуги',
                'category':' / '.join(parts[1:]) if len(parts)>1 else 'Без категории',
                'price':price})
        row.catalog_published={'items':published,'published_at':timezone.now().isoformat(),'source_revision':row.revision}
        row.save(update_fields=['catalog_published'])
        return Response({'count':len(published),'with_price':sum(bool(item['price']) for item in published)})


class PublicServiceCatalog(APIView):
    authentication_classes=[]
    permission_classes=[]
    def get(self,request):
        snapshot=PaidServiceList.objects.filter(pk=1).values_list('catalog_published',flat=True).first()
        response=Response(snapshot or {'items':[],'published_at':None})
        response['Cache-Control']='no-store'
        return response


class PublicPaidServices(APIView):
    authentication_classes=[]
    permission_classes=[]
    def get(self,request):
        frozen=PaidServiceList.objects.filter(pk=1).values_list('published',flat=True).first()
        if not frozen:return Response({'items':[],'available':False})
        # Return only the frozen patient fields. No live joins to draft prices or NSI.
        items=[dict(id=x['id'],code=x.get('public_code') or x['code'],title=x['title'],group=x['group'],amount=x['amount']) for x in frozen['items']]
        response=Response(dict(available=True,items=items,title=frozen.get('title','Прейскурант платных медицинских услуг'),valid_from=frozen['valid_from'],checked_on=frozen['checked_on']))
        response['Cache-Control']='no-store'
        return response
