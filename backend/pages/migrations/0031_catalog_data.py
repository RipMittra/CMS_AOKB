from django.db import migrations
from django.utils.dateparse import parse_datetime


def transfer(apps, schema_editor):
    def model(name):
        return apps.get_model('pages', name)
    Row = model('PriceArchiveRow')
    Entry = model('CatalogEntry')
    state = model('CatalogState')(pk=1)
    groups = {}
    for owner in model('PaidServiceList').objects.select_for_update():
        checksum = owner.draft.get('sources', {}).get('xlsx', {}).get('sha256')
        imports = model('PriceImport').objects.filter(checksum=checksum, source_type='excel')
        origins = {}
        if checksum and imports.count() == 1:
            for row in imports.get().rows.all():
                if row.source_row:
                    origins[row.source_row] = row if row.source_row not in origins else None
        links = {}
        valid = dict(apps.get_model('nsi', 'NsiMedicalService').objects.filter(
            version_id=owner.draft.get('nsi_version')).values_list('pk','code'))
        for key in ('draft', 'published', 'catalog_published'):
            doc = getattr(owner, key)
            if not doc or 'items' not in doc:
                continue
            items = doc.pop('items')
            Row.objects.bulk_create([Row(owner=owner, section=key, ordinal=i, record=x)
                                     for i, x in enumerate(items)], batch_size=400)
            if key == 'published':
                continue
            edition = model('CatalogEdition').objects.create(
                published_at=parse_datetime(doc['published_at']) if key == 'catalog_published' and doc.get('published_at') else None)
            entries = []
            used = set()
            for i, x in enumerate(items):
                category = x.get('category') or x.get('catalog_category') or 'Без категории'
                group = x.get('catalog_group') or x.get('group') or 'Без группы'
                if (category, group) not in groups:
                    cat, _ = model('CatalogCategory').objects.get_or_create(title=category)
                    groups[category, group] = model('CatalogGroup').objects.create(category=cat, title=group)
                price = x.get('price') if key == 'catalog_published' else x.get('manual_price',
                    x.get('amount') if x.get('nsi_id') and set(x.get('flags', [])) <= {'source_recognition_review'} else None)
                identity = str(x['id']), x.get('code'), x['title']
                if key == 'draft':
                    row = origins.get(x.get('source_row'))
                    origin = row.pk if row and (row.code,row.title,str(row.amount)) == (
                        x.get('code'),x['title'],x.get('amount')) else None
                    nsi = x.get('nsi_id') if valid.get(x.get('nsi_id')) == x.get('code') else None
                    links[identity] = origin, nsi
                origin, nsi = links.get(identity, (None, None))
                if origin in used:
                    origin = None
                used.add(origin)
                entries.append(Entry(edition=edition, ordinal=i, legacy_key=str(x['id']), kind='legacy',
                    origin_id=origin, nsi_id=nsi,
                    title=x['title'], code=x.get('code') or '', price=price if price not in ('', None) else None,
                    group=groups[category, group]))
            Entry.objects.bulk_create(entries, batch_size=400)
            if key == 'draft':
                state.draft = edition
            else:
                state.live = edition
        owner.save()
    state.save()


def restore(apps, schema_editor):
    for owner in apps.get_model('pages', 'PaidServiceList').objects.all():
        for key in ('draft', 'published', 'catalog_published'):
            doc = getattr(owner, key)
            if doc is not None:
                doc['items'] = list(owner.archive_rows.filter(section=key).order_by('ordinal').values_list('record', flat=True))
        owner.save()


class Migration(migrations.Migration):
    dependencies = [('pages', '0030_relational_catalog')]
    operations = [migrations.RunPython(transfer, restore)]
