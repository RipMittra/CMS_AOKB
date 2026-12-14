from .models import ContactDirectory, Page, PagePublication


def main_contact_block(document):
    candidates = [
        block for block in (document or {}).get('blocks', [])
        if block.get('type') == 'contactDirectory' and not block.get('hidden')
        and block.get('data', {}).get('siteContacts') is True
    ]
    return candidates[0] if len(candidates) == 1 else None


def contact_directory_sources():
    publication = PagePublication.objects.filter(path='/contacts/', is_active=True).first()
    page = publication.page if publication else Page.objects.filter(slug='contacts', parent__isnull=True).first()
    draft = main_contact_block(page.content) if page else None
    published = main_contact_block(publication.content) if publication else None
    if draft is None and published is None:
        review = Page.objects.filter(slug='contacts-review', parent__isnull=True).first()
        draft = main_contact_block(review.content) if review else None
    return draft, published


def published_contact_block():
    """The public API may read only independently published or page-snapshot data."""
    published = ContactDirectory.objects.filter(pk=1).values_list('published_block', flat=True).first()
    if published is not None:
        return published
    publication = PagePublication.objects.filter(path='/contacts/', is_active=True).first()
    return main_contact_block(publication.content) if publication else None


def contact_public_content(publication):
    content = publication.content
    original = main_contact_block(content)
    published = ContactDirectory.objects.filter(pk=1).values_list('published_block', flat=True).first()
    source = published if published is not None else original
    # Historic contacts may not yet have IDs. They cannot be selected by ID.
    # With no published source, selected blocks must not expose stale local copies.
    entries = {entry['id']: entry for entry in (source or {}).get('data', {}).get('entries', []) if entry.get('id')}

    def resolve(blocks):
        result = []
        for block in blocks:
            data = block.get('data', {})
            if block['type'] == 'contactDirectory' and not data.get('siteContacts') and data.get('contactMode') == 'selected':
                block = {**block, 'data': {**data, 'entries': [
                    entries[key] for key in dict.fromkeys(data.get('selectedContactIds', [])) if key in entries
                ]}}
            elif published and original and block['id'] == original['id'] == published['id']:
                block = {**block, 'data': published['data']}
            if 'children' in block:
                block = {**block, 'children': resolve(block['children'])}
            result.append(block)
        return result
    return {**content, 'blocks': resolve(content['blocks'])}
