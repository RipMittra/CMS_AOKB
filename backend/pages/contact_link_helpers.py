from .public_urls import digest


def contact_fragment(block_id, entry_id):
    return "contact-" + digest(f"{block_id}\0{entry_id}")


def legacy_contact_fragment(block_id, entry_id):
    def part(value):return '-'.join(format(ord(char),'x') for char in str(value))
    return 'contact-'+part(block_id)+'--'+part(entry_id)
