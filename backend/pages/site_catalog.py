"""Versioned service catalogue. All lists are sliced in SQL."""
from collections import Counter, defaultdict
from django.db.models.functions import Coalesce, RowNumber
from django.db.models import F, Window, Exists, OuterRef
from uuid import UUID

from django.db import transaction
from django.db.models import Count, Min, Max, Q
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from nsi.models import NsiMedicalService
from nsi.repository import available
from nsi.services.parser import normalize_code
from .cms_api import CmsAPIView
from .cms_service import CmsError
from .models import (CatalogCategory, CatalogGroup, CatalogEntry, CatalogEdition,
                     CatalogState, PriceImport, PriceImportRow)
from .price_workspace_api import access

SIZE = 50
INCLUDED = ('matched', 'local', 'legacy', 'manual')
PENDING = ('missing','ambiguous','invalid','deferred','excluded')


def check(ok, message='Некорректные данные.'):
    if not ok:
        raise CmsError('validation_error', message)


def number(value):
    check(type(value) in (str, int) and str(value).isascii() and
          str(value).isdecimal() and len(str(value)) <= 18)
    return int(value)


def source_id(value):
    try:
        return UUID(str(value))
    except ValueError:
        raise CmsError('validation_error', 'Выберите прейскурант.')


def search_rows(qs, params, fields):
    query = params.get('q', '').strip()[:200]
    check('\x00' not in query)
    if query:
        condition = Q()
        for field in fields:
            condition |= Q(**{field + '__icontains': query})
        qs = qs.filter(condition)
    return qs


def page(qs, params, fields):
    if fields:
        qs = search_rows(qs,params,fields)
    start = number(params.get('offset', 0))
    return qs.count(), qs[start:start + SIZE]


def taxonomy(qs):
    links = (qs.exclude(group=None).values(
        'group_id','group__original_id','group__title','group__category_id',
        'group__category__original_id','group__category__title')
        .annotate(total=Count('pk'),first_row=Min('ordinal')).order_by('first_row'))
    return [dict(group_id=x['group__original_id'] or x['group_id'],
                 group__title=x['group__title'], count=x['total'],
                 group__category_id=x['group__category__original_id'] or x['group__category_id'],
                 group__category__title=x['group__category__title']) for x in links]


def structure(edition):
    if not edition:
        return []
    totals = dict(edition.entries.values('group_id').annotate(n=Count('pk')).values_list('group_id','n'))
    cats = {c.pk:dict(id=c.pk,title=c.title,groups=[],count=0) for c in edition.categories.order_by('title')}
    for g in edition.groups.order_by('title'):
        cat = cats[g.category_id]
        cat['groups'].append(dict(id=g.pk,title=g.title,count=totals.get(g.pk,0)))
        cat['count'] += totals.get(g.pk,0)
    return list(cats.values())


def edit_structure(draft, data, live=None):
    name = data.get('name')
    check(isinstance(name,str) and 0 < len(name.strip()) <= 300 and '\x00' not in name, 'Укажите название.')
    name = name.strip()
    key = number(data.get('key') or 0)
    check(data.get('node') in ('category','group'))
    is_group = data.get('node') == 'group'
    manager = draft.groups if is_group else draft.categories
    old = manager.filter(pk=key).first() if key else None
    check(not key or old, 'Элемент отсутствует в черновике.')
    attrs = dict(title=name, original_id=(old.original_id or old.pk) if old else None)
    if is_group:
        cat = draft.categories.filter(pk=number(data.get('parent'))).first()
        check(cat, 'Выберите категорию.')
        attrs['category'] = cat
    others = manager.exclude(pk=key)
    if is_group:
        others = others.filter(category=cat)
    check(not others.filter(title__iexact=name).exists(), 'Такое название уже есть.')
    # Recreating an existing public path must preserve its block selection.
    if live and not old:
        nodes = live.groups.select_related('category') if is_group else live.categories.all()
        matches = [node for node in nodes if node.title.casefold() == name.casefold()
                   and (not is_group or (node.category.original_id or node.category_id)
                        == (cat.original_id or cat.pk))]
        if len(matches) == 1:
            root = matches[0].original_id or matches[0].pk
            if not manager.filter(Q(pk=root) | Q(original_id=root)).exists():
                attrs['original_id'] = root
    new = manager.model.objects.create(**attrs)
    manager.add(new)
    if not old:
        return
    manager.remove(old)
    if is_group:
        draft.entries.filter(group=old).update(group=new)
    else:
        for group in list(draft.groups.filter(category=old)):
            replacement = CatalogGroup.objects.create(category=new, title=group.title,
                                                      original_id=group.original_id or group.pk)
            draft.groups.remove(group)
            draft.groups.add(replacement)
            draft.entries.filter(group=group).update(group=replacement)


def filtered(rows, params):
    kind = params.get('kind')
    if kind == 'unassigned':
        rows = rows.filter(group=None)
    elif kind == 'edited':
        rows = rows.filter(manual=True)
    elif kind:
        rows = rows.filter(kind=kind)
    if params.get('group'):
        rows = rows.filter(group_id=number(params['group']))
    if params.get('category'):
        rows = rows.filter(group__category_id=number(params['category']))
    return search_rows(rows,params,['code','source_code','title','nsi__name','group__title','group__category__title','origin__raw_group'])


def changes(draft, live, params):
    # Sequence identical tariffs within each edition so EXCEPT preserves duplicate counts.
    fields = ('code','title','price','group__category__title','group__title')
    def records(edition):
        return CatalogEntry.objects.filter(edition_id=edition,kind__in=INCLUDED).annotate(
            occurrence=Window(RowNumber(), partition_by=[F(k) for k in fields], order_by=F('ordinal').asc())
        ).values_list(*fields,'occurrence')
    new, old = records(draft.pk if draft else None), records(live.pk if live else None)
    added, removed = new.difference(old), old.difference(new)
    total = old.count()
    missing = removed.count()
    result = dict(added=added.count(), removed=missing, unchanged=total-missing,
                  total=total, published=live.published_at if live else None, items=[])
    if params.get('diff') in ('added','removed'):
        start = number(params.get('diffOffset',0))
        rows = added if params['diff']=='added' else removed
        result['items'] = [dict(code=code,title=title,price=str(price) if price is not None else None,
                                category=category,group=group)
                           for code,title,price,category,group,_ in
                           rows.order_by(*fields,'occurrence')[start:start+20]]
    return result


def serialize(row):
    return dict(id=row.pk, title=row.title, code=row.code, price=str(row.price) if row.price is not None else None,
                group=row.group.title if row.group_id else '',
                category=row.group.category.title if row.group_id else '')


def clean(value, limit, required=False):
    check(isinstance(value,str) and len(value)<=limit and '\x00' not in value, 'Проверьте длину и формат поля.')
    value = value.strip()
    check(value or not required, 'Укажите наименование услуги.')
    return value


def parse_price(value):
    from .price_import.parser import amount, ImportError
    if value in ('',None):
        return None
    try:
        return amount(clean(value,32))
    except ImportError as exc:
        raise CmsError('validation_error', str(exc)) from exc


def classify(item, records):
    ids = records.get(normalize_code(item.code), [])
    if not item.title.strip() or item.amount is None or (
        not item.code and item.raw_code.strip() and item.status not in ('verified','imported')):
        return 'invalid',None
    if not item.code.strip():
        return 'local',None
    if len(ids)==1:
        return 'matched',ids[0]
    return ('ambiguous' if ids else 'missing'),None


def price_paths(job, items):
    paths = {}
    if job.source_type in ('pdf','scanned_pdf'):
        from .price_import.headings import pdf_paths
        paths = dict(zip((i.pk for i in items), pdf_paths(vars(i) for i in items)))
    paths.update({i.pk:i.raw_group for i in items if i.raw_group})
    return paths


def automatic_groups(edition, old, rows, paths, live):
    # Reuse the published identities even when the previous draft had no tree.
    categories, groups = {}, {}
    for tree in (live, old):
        if not tree:
            continue
        for cat in tree.categories.select_related('original'):
            if cat.original_id:
                categories[cat.original.title.casefold()] = cat
            categories[cat.title.casefold()] = cat
        for node in tree.groups.select_related('category','original'):
            parent = node.category.original_id or node.category_id
            if node.original_id:
                groups[parent,node.original.title.casefold()] = node
            groups[parent,node.title.casefold()] = node
    changed = []
    used_categories, used_groups = set(), set()
    for row in rows:
        path = paths.get(row.origin_id, '')
        if not path or row.kind not in INCLUDED:
            continue
        category, _, group = path.partition(' / ')
        category, group = category.strip(), group.strip() or 'Общие услуги'
        if not category or max(len(category),len(group)) > 300:
            continue
        key = category.casefold()
        if key not in categories:
            categories[key] = CatalogCategory.objects.create(title=category)
        parent = categories[key]
        key = (parent.original_id or parent.pk,group.casefold())
        if key not in groups:
            groups[key] = CatalogGroup.objects.create(category=parent,title=group)
        node = groups[key]
        if node.category_id != parent.pk:
            node = CatalogGroup.objects.create(category=parent,title=node.title,
                                               original_id=node.original_id or node.pk)
            groups[key] = node
        if row.group_id != node.pk:
            row.group = node
            changed.append(row)
        used_categories.add(parent.pk)
        used_groups.add(row.group_id)
    if used_categories:
        edition.categories.add(*used_categories)
        edition.groups.add(*used_groups)
    return changed


def distribute(draft, live, rows, data):
    check(data.get('confirmed') is True, 'Подтвердите распределение.')
    job = PriceImport.objects.select_for_update().filter(
        pk=draft.source_id, import_revision=draft.source_revision).first()
    check(job, 'Прейскурант изменён или отсутствует. Повторите сравнение.')
    items = list(job.rows.order_by('ordinal').only('source_row','raw_amount','raw_code','raw_title','raw_group'))
    paths = price_paths(job, items)
    candidates = rows.filter(origin__price_import=job).exclude(origin__status='excluded')
    if data['action'] == 'distribute_missing':
        candidates = candidates.filter(group=None)
    changed = automatic_groups(draft, draft, candidates, paths, live)
    if changed:
        CatalogEntry.objects.bulk_update(changed, ['group'], batch_size=400)
    return dict(assigned=len(changed), remaining=rows.filter(group=None).count())


def compare(data, live):
    job = PriceImport.objects.select_for_update().filter(pk=source_id(data.get('source'))).first()
    check(job and job.status in ('review','verified','committed') and
          job.import_revision == data.get('source_revision'), 'Обновите список. Нужен обработанный прейскурант.')
    version = available().select_for_update().filter(pk=number(data.get('version'))).first()
    check(version, 'Выберите доступную редакцию НСИ.')
    mode = data.get('structure','reuse' if data.get('reuse') is True else 'empty')
    check(mode in ('empty','tree','reuse','auto'))
    records = defaultdict(list)
    for code, pk, official_code, name in version.medical_services.filter(is_active=True).exclude(normalized_code='').values_list('normalized_code','pk','code','name').iterator():
        records[code].append((pk,official_code,name))
    edition = CatalogEdition.objects.create(source=job, version=version, source_revision=job.import_revision)
    old = CatalogEdition.objects.filter(pk=data.get('edition')).first()
    overrides, by_key, previous = {}, defaultdict(list), {}
    old_counts = Counter()
    assigned_by_origin = {}
    if old:
        if mode in ('tree','reuse'):
            edition.categories.set(old.categories.all())
            edition.groups.set(old.groups.all())
        for row in old.entries.select_related('origin').iterator():
            if row.origin_id:
                old_counts[normalize_code(row.origin.code),row.origin.title] += 1
            if row.manual:
                overrides[row.pk] = row
                if row.origin_id:
                    by_key[(normalize_code(row.origin.code),row.origin.title)].append(row.pk)
            if mode=='reuse' and row.group_id and row.kind in INCLUDED:
                if not row.origin_id:
                    continue
                assigned_by_origin[row.origin_id] = row.group_id
                key = (normalize_code(row.origin.code),row.origin.title)
                if previous.setdefault(key,row.group_id)!=row.group_id:
                    previous[key]=None
    by_origin = {r.origin_id:r.pk for r in overrides.values() if r.origin_id}
    items = list(job.rows.order_by('ordinal').only(
        'ordinal','code','raw_code','title','amount','status','source_row',
        'raw_amount','raw_title','raw_group'))
    sources = [i for i in items if i.status != 'excluded']
    check(sources, 'Нет строк для сравнения.')
    occurrences = Counter((normalize_code(i.code),i.title) for i in sources)
    rows = []

    def carry(row, item=None):
        # Copy the decision, including its original NSI link; never rewrite the previous edition.
        row.pk = None
        row.edition = edition
        row.ordinal = len(rows)+1
        if mode!='reuse':
            row.group_id = None
        if item:
            if row.origin_id != item.pk and row.kind in INCLUDED:
                # Carry a decision about identity, not an obsolete source tariff.
                if row.price == row.origin.amount:
                    row.price = item.amount
                if item.amount is None or row.price != item.amount:
                    row.kind = 'deferred'
                    row.group_id = None
            row.origin = item
            row.source_code = item.code or item.raw_code
        rows.append(row)

    for item in sources:
        key = (normalize_code(item.code),item.title)
        original = by_origin.get(item.pk)
        if not original and occurrences[key]==old_counts[key]==1 and len(by_key[key])==1:
            candidate = overrides.get(by_key[key][0])
            if candidate and candidate.origin.price_import_id!=job.pk:
                original = candidate.pk
        if original in overrides:
            carry(overrides.pop(original),item)
            continue
        kind,match = classify(item, records)
        nsi,code,title = match or (None,item.code,item.title)
        rows.append(CatalogEntry(edition=edition,ordinal=len(rows)+1,origin=item,kind=kind,nsi_id=nsi,
            source_code=item.code or item.raw_code,code=code,title=title,price=item.amount,
            group_id=assigned_by_origin.get(item.pk, previous.get(key)) if kind in INCLUDED else None))
    archived = 0
    for row in overrides.values():
        if row.origin_id:
            archived += 1
        else:
            carry(row)
    if mode == 'auto':
        automatic_groups(edition,old,rows,price_paths(job,items),live)
    CatalogEntry.objects.bulk_create(rows,batch_size=400)
    return edition, archived


def selection(rows,data):
    if data.get('all') is True:
        params = data.get('filters')
        check(isinstance(params,dict) and all(isinstance(params.get(k),str) for k in ('q','kind','group','category')))
        selected = filtered(rows,params)
        check(selected.exists() and selected.count()==data.get('count'), 'Обновите выборку.')
        return selected
    ids = data.get('ids')
    check(isinstance(ids,list) and 0<len(ids)<=SIZE, 'Выберите услуги.')
    selected = rows.filter(pk__in=[number(i) for i in ids])
    check(selected.count()==len(ids), 'Обновите выбранные услуги.')
    return selected


def decide(draft,data,user):
    decision = data.get('decision')
    check(decision in ('local','excluded','deferred','link'))
    rows = draft.entries.all()
    if data.get('view')=='groups':
        rows=rows.filter(kind__in=INCLUDED)
    else:
        check(data.get('view')=='compare')
    chosen = selection(rows,data)
    common = dict(manual=True,edited_by=user,edited_at=timezone.now(),decision_note=clean(data.get('note',''),500))
    if decision in ('local','link'):
        check(not chosen.filter(Q(title='')|Q(price__isnull=True)).exists(),
              'Сначала исправьте строки без названия или цены.')
        if decision=='local':
            chosen.update(kind='local',nsi=None,code='',**common)
        else:
            record=pick_nsi(data.get('nsi'))
            check(not draft.version_id or record.version_id == draft.version_id,
                  'Выберите запись из редакции НСИ текущего сравнения.')
            check(chosen.exclude(code='').exists() and not chosen.filter(code='').exists()
                  and chosen.order_by().values('code').distinct().count()==1,
                  'Для группового сопоставления выберите строки с одним исходным кодом.')
            chosen.update(kind='manual',nsi=record,code=record.code,title=record.name,**common)
    else:
        chosen.update(kind=decision,group=None,**common)


def pick_nsi(key):
    record=NsiMedicalService.objects.filter(pk=number(key),version__in=available(),is_active=True).exclude(normalized_code='').first()
    check(record,'Выберите действующую запись НСИ.')
    return record


def save_entry(draft,data,user):
    key=data.get('key')
    if key:
        row=draft.entries.filter(pk=number(key)).first()
        check(row,'Услуга не найдена в этом черновике.')
    else:
        row=CatalogEntry(edition=draft,ordinal=(draft.entries.aggregate(last=Max('ordinal'))['last'] or 0)+1)
        if data.get('origin'):
            job=PriceImport.objects.select_for_update().filter(pk=source_id(data.get('source'))).first()
            check(job and job.import_revision==data.get('source_revision') and job.status in ('review','verified','committed'),
                  'Обновите прейскурант.')
            item=job.rows.exclude(status='excluded').filter(pk=source_id(data['origin'])).first()
            check(item, 'Позиция прейскуранта недоступна.')
            check(not draft.entries.filter(origin=item).exists(), 'Эта строка уже есть в черновике. Откройте её в результатах формирования.')
            row.origin=item
            row.source_code=item.code or item.raw_code
    row.title=clean(data.get('title'),500,True)
    row.price=parse_price(data.get('price'))
    row.nsi=pick_nsi(data['nsi']) if data.get('nsi') else None
    row.code=row.nsi.code if row.nsi else clean(data.get('code',''),100)
    if row.origin_id and not row.nsi and row.code:
        check(False,'Для кода прейскуранта выберите соответствие НСИ или добавьте услугу как локальную без нормативного кода.')
    row.kind='manual' if row.code else 'local'
    row.group=None
    if data.get('target'):
        row.group=draft.groups.filter(pk=number(data['target'])).first()
        check(row.group,'Группа отсутствует в текущем черновике.')
    row.manual=True
    row.edited_by=user
    row.edited_at=timezone.now()
    row.decision_note=clean(data.get('note',''),500)
    row.save()


class Directory(CmsAPIView):
    def get(self, request):
        access(request.user)
        params = request.query_params
        state = CatalogState.objects.filter(pk=1).first() or CatalogState(pk=1)
        edition = state.draft
        view = params.get('view', 'compare')
        result = dict(tree=structure(edition), edition=state.draft_id, revision=edition.revision if edition else 0,
                      live=state.live_id, versions=list(available().annotate(total=Count('medical_services')).order_by('-imported_at','-pk').values('id','version','imported_at','total')),
                      sources=[dict(id=str(j.pk), name=j.diagnostics.get('filename') or j.source_type,
                                    status=j.status, revision=j.import_revision, date=j.created_at, total=j.total, missing=j.missing,
                                    pages=len(j.diagnostics.get('pages') or []),
                                    empty_pages=sum(not p.get('rows') for p in (j.diagnostics.get('pages') or [])))
                               for j in PriceImport.objects.annotate(total=Count('rows'),missing=Count('rows',filter=Q(rows__amount=None,rows__pk__isnull=False))).order_by('-created_at')])
        result['history'] = [dict(id=e.pk, created=e.created, name=e.source.diagnostics.get('filename') if e.source_id else 'Черновик без сравнения',
                                  version=e.version.version if e.version_id else '')
                             for e in CatalogEdition.objects.filter(published_at=None).exclude(pk=state.draft_id).exclude(pk=state.live_id)
                             .select_related('source','version').order_by('-pk')]
        if view == 'nsi':
            rows = NsiMedicalService.objects.filter(version__in=available(), version_id=number(params.get('version') or 0))
            count, rows = page(rows.order_by('normalized_code','pk'), params, ['code','name'])
            items = [dict(id=r.pk, code=r.code, title=r.name, active=r.is_active,external_id=r.external_id,version_id=r.version_id) for r in rows]
        elif view == 'prices':
            rows = PriceImportRow.objects.filter(price_import_id=source_id(params['source'])) if params.get('source') else PriceImportRow.objects.none()
            if params.get('kind') == 'missing':
                rows = rows.filter(amount=None)
            elif params.get('kind') == 'local':
                rows = rows.filter(code='').filter(Q(raw_code='') | Q(status__in=['verified','imported']))
            elif params.get('kind') == 'errors':
                rows = rows.exclude(status__in=['verified','excluded','imported']).filter(
                    Q(amount=None)|Q(title='')|Q(code='',raw_code__gt='')|(Q(flags__1__isnull=False) & (
                        ~Q(flags__0__in=['PDF: сверить каждое поле с оригиналом','OCR: сверить каждое поле с оригиналом'])
                        | Q(flags__2__isnull=False))))
            rows = rows.annotate(in_catalog=Exists(CatalogEntry.objects.filter(
                edition_id=state.draft_id, origin_id=OuterRef('pk'))))
            count, rows = page(rows, params, ['code','title','raw_group'])
            items = [dict(id=r.pk, code=r.code, raw_code=r.raw_code, title=r.title or r.raw_title, page=r.source_page,
                          flags=[f for f in r.flags if f not in ('Сверьте с утверждённым документом','Уточните классификацию','Название отличается от НСИ')] if r.status=='review' else [],
                          unit=r.unit, row_revision=r.row_revision, in_catalog=r.in_catalog, line=r.source_row,
                          price=r.amount, group=r.raw_group, excluded=r.status=='excluded') for r in rows]
        else:
            rows = CatalogEntry.objects.filter(edition_id=state.draft_id)
            counts = {r['kind']:r['n'] for r in rows.values('kind').annotate(n=Count('pk'))}
            result.update(counts=counts, included=sum(counts.get(k,0) for k in INCLUDED),
                          unassigned=rows.filter(kind__in=INCLUDED, group=None).count(),
                          source=str(edition.source_id) if edition and edition.source_id else None,
                          version=edition.version_id if edition else None)
            result['manual_count']=rows.filter(manual=True).count()
            result['price_changed']=bool(edition and edition.source_id and edition.source_revision!=edition.source.import_revision)
            if view == 'groups':
                rows = rows.filter(kind__in=INCLUDED)
                result['changes'] = changes(edition,state.live,params)
            rows = filtered(rows,params)
            count, rows = page(rows.select_related('group__category','nsi','origin').order_by('ordinal'), params, [])
            items = [dict(**serialize(r), kind=r.kind, nsi=r.nsi.name if r.nsi_id else '',
                          record=dict(id=r.nsi_id,name=r.nsi.name,code=r.nsi.code,external_id=r.nsi.external_id,
                                      version_id=r.nsi.version_id) if r.nsi_id else None,
                          target=r.group_id,manual=r.manual,origin=str(r.origin_id) if r.origin_id else None,
                          source_code=r.source_code, note=r.decision_note,
                          original_title=r.origin.title if r.origin_id else '',
                          original_price=str(r.origin.amount) if r.origin_id and r.origin.amount is not None else None,
                          price_differs=bool(r.manual and r.origin_id and r.origin.amount != r.price),
                          heading=r.origin.raw_group if r.origin_id else '', page=r.origin.source_page if r.origin_id else None,
                          line=r.origin.source_row if r.origin_id else None) for r in rows]
        return Response(dict(**result, items=items, count=count))

    @transaction.atomic
    def post(self, request):
        access(request.user, True)
        data = request.data
        check(isinstance(data, dict))
        state, _ = CatalogState.objects.select_for_update().get_or_create(pk=1)
        draft = state.draft
        if (type(data.get('revision')) is not int or data.get('edition') != state.draft_id
                or data.get('revision') != (draft.revision if draft else 0)):
            raise CmsError('revision_conflict', 'Справочник изменён. Обновите список.', 409)
        action = data.get('action')
        if action == 'restore':
            old = CatalogEdition.objects.filter(pk=number(data.get('old')), published_at=None).first()
            check(old and old.pk not in (state.draft_id, state.live_id))
            old.revision += 1
            old.save(update_fields=['revision'])
            state.draft = old
            state.save(update_fields=['draft'])
            return Response({'edition':old.pk})
        if action == 'compare':
            state.draft, archived = compare(data, state.live)
            state.save(update_fields=['draft'])
            return Response({'edition':state.draft_id, 'archived':archived})
        if not draft and action in ('save_entry','structure'):
            draft=CatalogEdition.objects.create()
            state.draft=draft
            state.save(update_fields=['draft'])
        check(draft and draft.pk != state.live_id, 'Сначала сравните источники.')
        rows = draft.entries.filter(kind__in=INCLUDED)
        result = {}
        if action in ('distribute_missing','distribute_all'):
            result = distribute(draft, state.live, rows, data)
        elif action == 'structure':
            edit_structure(draft,data,state.live)
        elif action == 'assign':
            target = draft.groups.filter(pk=number(data.get('target'))).first()
            check(target, 'Выберите группу черновика.')
            selection(rows,data).update(group=target)
        elif action=='save_entry':
            save_entry(draft,data,request.user)
        elif action=='decide':
            decide(draft,data,request.user)
        elif action == 'publish':
            check(data.get('confirmed') is True and rows.exists(), 'Подтвердите публикацию непустого списка.')
            check(not rows.filter(group=None).exists(), 'Распределите все услуги по группам.')
            check(not rows.filter(nsi__isnull=False).exclude(nsi__version__in=available(),nsi__is_active=True).exists(),
                  'Проверьте привязки услуг к недоступным записям НСИ.')
            if draft.source_id:
                check(PriceImport.objects.select_for_update().filter(pk=draft.source_id, import_revision=draft.source_revision).exists()
                      and available().filter(pk=draft.version_id).exists(), 'Источники изменились. Повторите сравнение.')
            live = CatalogEdition.objects.create(source=draft.source, version=draft.version,
                source_revision=draft.source_revision, published_at=timezone.now())
            live.groups.set(draft.groups.all())
            live.categories.set(draft.categories.all())
            copies = []
            for row in rows.iterator():
                row.pk = None
                row.edition = live
                copies.append(row)
            CatalogEntry.objects.bulk_create(copies, batch_size=400)
            state.live = live
            state.save(update_fields=['live'])
        else:
            raise CmsError('validation_error', 'Неизвестное действие.')
        draft.revision += 1
        draft.save(update_fields=['revision'])
        return Response({'revision': draft.revision, **result})


class PublicServiceCatalog(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        params = request.query_params
        live = CatalogState.objects.filter(pk=1).values_list('live_id',flat=True).first()
        rows = CatalogEntry.objects.filter(edition_id=live).select_related('group__category')
        try:
            if params.get('snapshot') and number(params['snapshot']) != live:
                return Response({'changed':True},status=409,headers={'Cache-Control':'no-store'})
            if params.get('selection') == 'selected' and not (params.get('categories') or params.get('groups')):
                rows = rows.none()
            if params.get('categories') or params.get('groups'):
                def ids(key):
                    values = params.get(key,'').split(',')
                    check(len(values) <= 300)
                    return [number(x) for x in values if x]
                rows = rows.alias(stable_group=Coalesce('group__original_id','group_id'),
                                  stable_category=Coalesce('group__category__original_id','group__category_id'))
                rows = rows.filter(Q(stable_group__in=ids('groups')) | Q(stable_category__in=ids('categories')))
            if params.get('taxonomy'):
                rows = search_rows(rows,params,['title','code','group__title','group__category__title'])
                return Response({'groups':taxonomy(rows),'snapshot':live},headers={'Cache-Control':'no-store'})
            count, rows = page(rows.order_by('group__category__title','group__title','ordinal'), params,
                               ['title','code','group__title','group__category__title'])
        except CmsError:
            return Response({'items':[], 'count':0}, status=400)
        return Response({'items':[serialize(r) for r in rows], 'count':count},
                        headers={'Cache-Control':'no-store'})
