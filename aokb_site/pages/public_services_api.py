"""Published catalog only: never joins draft Service for public fields."""
import re
from zoneinfo import ZoneInfo
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db import DatabaseError
from django.utils import timezone
from .models import ServicePublication
from .service_publication import expired_price_blocks


def catalog_prices(publication, today):
    expired = expired_price_blocks(publication, today)
    return [
        {'id': block['id'], 'title': block['data']['title'], 'description': block['data']['description']}
        for block in publication.content.get('blocks', [])
        if block['type'] == 'text' and block['id'] in publication.price_validity and block['id'] not in expired
    ]

class PublicServices(APIView):
    authentication_classes=[]
    permission_classes=[]
    def get(self,request):
        q=request.query_params.get('q','')
        category=request.query_params.get('category','')
        location=request.query_params.get('location','')
        offset=request.query_params.get('offset','0')
        if len(q)>200 or len(category)>100 or (location and not re.fullmatch(r'[0-9a-f]{32}', location)) or not offset.isascii() or not offset.isdecimal() or int(offset)>100000:
            return Response({'error':'Некорректный запрос каталога.'},status=400)
        term=q.strip().casefold();items=[];categories={};locations={}
        try:
            for row in ServicePublication.objects.filter(is_active=True).defer('content', 'price_validity').iterator(chunk_size=200):
                if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',row.slug):continue
                groups=[{'id':g['id'],'title':g['title']} for g in row.categories[:10] if isinstance(g,dict) and isinstance(g.get('id'),str) and len(g['id'])<=100 and isinstance(g.get('title'),str) and len(g['title'])<=300] if isinstance(row.categories,list) else []
                for g in groups:categories[g['id']]=g['title']
                for place in row.locations:
                    locations.setdefault(place['id'], place)
                aliases=[x for x in row.search_aliases if isinstance(x,str)] if isinstance(row.search_aliases,list) else []
                if category and not any(g['id']==category for g in groups):continue
                if location and not any(place['id']==location for place in row.locations):continue
                if term and not any(term in x.casefold() for x in [row.title,row.summary,*aliases]):continue
                items.append(dict(id=str(row.service_id),title=row.title,summary=row.summary,path='/services/'+row.slug+'/',categories=groups,version=row.publication_version))
        except DatabaseError:
            return Response({'error':'Каталог временно недоступен.'},status=503)
        start=int(offset)
        page = items[start:start+50]
        try:
            publications = {
                str(row.service_id): row
                for row in ServicePublication.objects.filter(
                    is_active=True, service_id__in=[item['id'] for item in page]
                )
            }
        except DatabaseError:
            return Response({'error':'Каталог временно недоступен.'},status=503)
        today = timezone.localdate(timezone=ZoneInfo('Asia/Yakutsk')).isoformat()
        for item in page:
            publication = publications.get(item['id'])
            version = item.pop('version')
            item['prices'] = catalog_prices(publication, today) if publication and publication.publication_version == version else []
        response=Response({'items':page,'total':len(items),'next_offset':start+50 if start+50<len(items) else None,
                           'categories':[{'id':k,'title':v} for k,v in sorted(categories.items(),key=lambda x:(x[1],x[0]))],
                           'locations': sorted(locations.values(), key=lambda place: (place['title'], place['address'], place['id']))})
        response['Cache-Control']='no-store'
        return response
