import copy
import uuid
from django.core.management.color import no_style
from django.db import migrations


def transfer(apps, schema_editor):
    Page = apps.get_model('pages', 'Page')
    Publication = apps.get_model('pages', 'PagePublication')
    Employee = apps.get_model('pages', 'EmployeeRecord')
    alias = schema_editor.connection.alias

    def extract(document):
        blocks = copy.deepcopy(document.get('blocks', []))
        profile = next((b for b in blocks if b.get('type') == 'employees' and not b.get('hidden')
                        and len(b.get('data', {}).get('items', [])) == 1), None)
        if not profile:
            return None
        fields = {k: v for k, v in profile['data']['items'][0].items()
                  if k in ('name', 'position', 'department', 'imageUrl', 'description', 'biographyHtml', 'sourceUrl', 'experience')}
        if not fields.get('name', '').strip():
            return None
        extra = []
        for block in blocks:
            if block is profile or block.get('id') == 'employee-profile-title':
                continue
            if block.get('id') == 'employee-profile-biography' and not fields.get('biographyHtml'):
                fields['biographyHtml'] = block.get('data', {}).get('descriptionHtml', '')
            elif block.get('id') == 'employee-profile-source' and not fields.get('sourceUrl'):
                fields['sourceUrl'] = block.get('data', {}).get('url', '')
            else:
                extra.append(block)
        return {'fields': fields, 'extraBlocks': extra}

    for page in Page.objects.using(alias).filter(parent__slug='specialists', parent__parent__isnull=True):
        draft = extract(page.content)
        if not draft:
            continue
        publication = Publication.objects.using(alias).filter(page_id=page.pk).first()
        published = extract(publication.content) if publication else None
        Employee.objects.using(alias).create(
            id=page.pk, source_page_id=page.pk, client_id=uuid.uuid5(uuid.NAMESPACE_URL, 'aokb:employee-record:' + str(page.pk)),
            draft=draft, published=published, draft_revision=page.draft_revision,
            source_revision=publication.source_revision if publication and published else 0,
            publication_version=publication.publication_version if publication else 0,
            is_active=bool(publication and publication.is_active and published),
        )
    for sql in schema_editor.connection.ops.sequence_reset_sql(no_style(), [Employee]):
        schema_editor.execute(sql)


class Migration(migrations.Migration):
    dependencies = [('pages', '0018_employee_records')]
    # Keep a reversal from silently dropping employee edits created after transfer.
    operations = [migrations.RunPython(transfer)]
