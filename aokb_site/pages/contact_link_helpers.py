def contact_fragment(block_id, entry_id):
    def part(value):return '-'.join(format(ord(char),'x') for char in str(value))
    return 'contact-'+part(block_id)+'--'+part(entry_id)
