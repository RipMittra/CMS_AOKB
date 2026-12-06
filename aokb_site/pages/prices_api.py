"""Private price revisions. Content is immutable; confirmation is a separate command."""
import re
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo
from django.db import transaction
from django.utils import timezone
from rest_framework.response import Response
from .models import PriceListRevision, PriceItem
from .services_api import ServiceBase, payload, replay, complete
from .service_validation import obj, text, rows, ident, sources
from .medical_units_api import require_editor
from .cms_service import lock_site, uuid_value, CmsError


def price_current(revision):
    today=timezone.localdate(timezone=ZoneInfo('Asia/Yakutsk'))
    return bool(revision.confirmed_at and revision.valid_from and revision.valid_from<=today and (revision.valid_until is None or today<=revision.valid_until))


def represent_price(row):
    return dict(id=str(row.id),title=row.title,source_url=row.source_url,valid_from=row.valid_from.isoformat() if row.valid_from else None,
                valid_until=row.valid_until.isoformat() if row.valid_until else None,
                confirmed=bool(row.confirmed_at),current=price_current(row),currency='RUB',
                items=[dict(id=str(item.id),code=item.code,title=item.title,amount=format(item.amount,'.2f'),unit=item.unit) for item in row.items.all()])


def parse_date(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',value):raise ValueError('Укажите дату в формате ГГГГ-ММ-ДД.')
    return date.fromisoformat(value)


class PriceRevisions(ServiceBase):
    def get(self,request):
        require_editor(request.user)
        limit=request.query_params.get('limit','20');offset=request.query_params.get('offset','0')
        if not limit.isascii() or not limit.isdecimal() or not 1<=int(limit)<=20 or not offset.isascii() or not offset.isdecimal() or int(offset)>100000:raise ValueError('Некорректная страница прейскурантов.')
        start=int(offset);count=int(limit)
        rows_=list(PriceListRevision.objects.prefetch_related('items')[start:start+count+1])
        return Response({'items':[represent_price(row) for row in rows_[:count]],'next_offset':start+count if len(rows_)>count else None})

    @transaction.atomic
    def post(self,request):
        require_editor(request.user);data=payload(request)
        obj(data,{'operation_id','client_id','title','source_url','valid_from','valid_until','items'},['operation_id','client_id','title','source_url','valid_from','items'])
        operation=uuid_value(data['operation_id'],'operation_id');client=uuid_value(data['client_id'],'client_id')
        _,user=lock_site(request.user);require_editor(user)
        key,digest,old=replay(user,'POST','/api/cms/price-revisions/',operation,data)
        if old is not None:return Response(old,status=201)
        source=sources([{'url':data['source_url']}])[0]['url']
        start=parse_date(data['valid_from']) if data['valid_from'] is not None else None
        end=parse_date(data['valid_until']) if data.get('valid_until') else None
        if start and end and end<start:raise ValueError('Дата окончания раньше начала.')
        if PriceListRevision.objects.filter(pk=client).exists():raise CmsError('price_conflict','Такая редакция уже существует.',409)
        items=rows(data['items'],100)
        if not items:raise ValueError('Добавьте хотя бы одну позицию.')
        normalized=[]
        for item in items:
            obj(item,{'id','title','code','amount','unit'},['id','title','amount','unit'])
            amount=item['amount']
            if not isinstance(amount,str) or not re.fullmatch(r'\d{1,10}(?:\.\d{1,2})?',amount):raise ValueError('Цена должна быть неотрицательной суммой с точностью до копеек.')
            normalized.append(dict(id=ident(item['id']),title=text(item['title'],500,True),code=text(item.get('code',''),100),amount=Decimal(amount),unit=text(item['unit'],100)))
        ids=[item['id'] for item in normalized]
        if len(set(ids))!=len(ids) or PriceItem.objects.filter(id__in=ids).exists():raise ValueError('Повторяющаяся или чужая позиция.')
        revision=PriceListRevision.objects.create(id=client,title=text(data['title'],300,True),source_url=source,valid_from=start,valid_until=end)
        for index,item in enumerate(normalized):PriceItem.objects.create(revision=revision,order=index,**item)
        result=represent_price(revision);complete(key,digest,result,201)
        return Response(result,status=201)


class PriceConfirm(ServiceBase):
    @transaction.atomic
    def post(self,request,pk):
        require_editor(request.user);data=payload(request)
        obj(data,{'operation_id','verified'},['operation_id','verified'])
        if data['verified'] is not True:raise ValueError('Подтвердите сверку позиций, сумм и периода с источником.')
        operation=uuid_value(data['operation_id'],'operation_id')
        _,user=lock_site(request.user);require_editor(user)
        key,digest,old=replay(user,'POST','/api/cms/price-revisions/'+str(pk)+'/confirm/',operation,data)
        if old is not None:return Response(old)
        row=PriceListRevision.objects.select_for_update().filter(pk=pk).first()
        if row is None:raise CmsError('price_not_found','Редакция не найдена.',404)
        if row.valid_from is None:raise CmsError('price_period_unknown','Перед подтверждением укажите дату начала действия по документу.',409)
        if row.confirmed_at is None:row.confirmed_at=timezone.now();row.save(update_fields=['confirmed_at'])
        result=represent_price(row);complete(key,digest,result,200)
        return Response(result)


class PriceRevisionDetail(ServiceBase):
    def get(self,request,pk):
        require_editor(request.user)
        row=PriceListRevision.objects.prefetch_related('items').filter(pk=pk).first()
        if row is None:raise CmsError('price_not_found','Редакция не найдена.',404)
        return Response(represent_price(row))
