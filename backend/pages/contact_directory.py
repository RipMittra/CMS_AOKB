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


def contact_public_content(publication):
    content = publication.content
    original = main_contact_block(content)
    published = ContactDirectory.objects.filter(pk=1).values_list('published_block', flat=True).first()
    if not published:
        return content
    if original is None:
        if any(block['id'] == published['id'] for block in content['blocks']):
            return content
        blocks = content['blocks']
        return {**content, 'blocks': [*blocks[:1], published, *blocks[1:]]}
    if published['id'] != original['id']:
        return content
    return {**content, 'blocks': [
        {**block, 'data': published['data']} if block['id'] == original['id'] else block
        for block in content['blocks']
    ]}
