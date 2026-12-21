"""Published catalog only: never joins draft Service for public fields."""
import re
from django.db import DatabaseError
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import ServicePublication
from .price_resolver import price_context, price_view, document_url
from nsi.services.parser import normalize_code


def catalog_prices(publication, today):
    from datetime import date
    if isinstance(today,str): today=date.fromisoformat(today)
    revision,items,today=price_context([publication],today)
    return price_view(publication,revision,items,today)[0]


def valid_groups(row):
    return [{'id':g['id'],'title':g['title']} for g in row[:10]
            if isinstance(g,dict) and isinstance(g.get('id'),str) and len(g['id'])<=100
            and isinstance(g.get('title'),str) and len(g['title'])<=300] if isinstance(row,list) else []


class PublicServices(APIView):
    authentication_classes=[]
    permission_classes=[]
    def get(self,request):
        q=request.query_params.get('q','').strip()
        category=request.query_params.get('category','')
        location=request.query_params.get('location','')
        offset=request.query_params.get('offset','0')
        conditions=request.query_params.get('conditions','')
        if (conditions not in ('','oms','paid') or len(q)>200 or len(category)>100
                or (location and not re.fullmatch(r'[0-9a-f]{32}', location))
                or not offset.isascii() or not offset.isdecimal() or len(offset)>6 or int(offset)>100000):
            return Response({'error':'Некорректный запрос каталога.'},status=400)
        start=int(offset)
        categories={};locations={}
        try:
            active=ServicePublication.objects.filter(is_active=True,slug__regex=r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
            # Menu metadata is independent of the selected filter; no price/content scan.
            for groups,places in active.values_list('categories','locations').iterator(chunk_size=200):
                for g in valid_groups(groups): categories[g['id']]=g['title']
                if isinstance(places,list):
                    for place in places:
                        if isinstance(place,dict) and all(isinstance(place.get(k),str) for k in ('id','title','address')):
                            locations.setdefault(place['id'],place)
            qs=active
            if category: qs=qs.filter(categories__contains=[{'id':category}])
            if location: qs=qs.filter(locations__contains=[{'id':location}])
            if conditions: qs=qs.filter(conditions__in=[conditions,'both'])
            if q:
                code=normalize_code(q)
                cyr=code.translate(str.maketrans('AB','АВ'))
                qs=qs.filter(Q(title__icontains=q)|Q(summary__icontains=q)|Q(search_aliases__icontains=q)|
                             Q(published_code__icontains=code)|Q(published_code__icontains=cyr))
            total=qs.count()
            publications=list(qs.select_related('published_nsi').prefetch_related('relational_price_links')
                              .order_by('title','service_id')[start:start+50])
            revision,prices,today=price_context(publications)
            versions=dict(ServicePublication.objects.filter(pk__in=[p.pk for p in publications],is_active=True)
                          .values_list('pk','publication_version'))
            page=[]
            for pub in publications:
                if versions.get(pub.pk)!=pub.publication_version:
                    # Reject a mixed snapshot if a concurrent publish replaced the links.
                    return Response({'error':'Каталог обновился. Повторите запрос.'},status=503)
                amounts,missing,_=price_view(pub,revision,prices,today)
                if pub.manual_price is not None and not amounts:
                    amounts=[{'id':'manual','title':'Стоимость','description':f'{pub.manual_price:.2f} ₽'}]
                    missing=False
                page.append(dict(id=str(pub.service_id),title=pub.title,summary=pub.summary,
                                 path='/services/'+pub.slug+'/',categories=valid_groups(pub.categories),
                                 conditions=pub.conditions,prices=amounts,price_missing=missing))
            response=Response({'items':page,'total':total,'next_offset':start+50 if start+50<total else None,
                               'price_document_url':document_url(revision),
                               'categories':[{'id':k,'title':v} for k,v in sorted(categories.items(),key=lambda x:(x[1],x[0]))],
                               'locations':sorted(locations.values(),key=lambda p:(p['title'],p['address'],p['id']))})
        except DatabaseError:
            return Response({'error':'Каталог временно недоступен.'},status=503)
        response['Cache-Control']='no-store'
        return response
