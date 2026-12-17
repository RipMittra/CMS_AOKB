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
    from .price_resolver import is_current
    return is_current(revision)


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

    def post(self,request):
        require_editor(request.user)
        raise CmsError('price_workspace_required','Используйте новый раздел прейскуранта.',409)


class PriceConfirm(ServiceBase):
    def post(self,request,pk):
        require_editor(request.user)
        raise CmsError('price_workspace_required','Используйте новый раздел прейскуранта.',409)


class PriceRevisionDetail(ServiceBase):
    def get(self,request,pk):
        require_editor(request.user)
        row=PriceListRevision.objects.prefetch_related('items').filter(pk=pk).first()
        if row is None:raise CmsError('price_not_found','Редакция не найдена.',404)
        return Response(represent_price(row))
