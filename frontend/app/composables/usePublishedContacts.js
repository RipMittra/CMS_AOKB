import { toEditorBlocks } from '~/shared/pageDocument.js'

export function usePublishedContacts() {
  return useFetch('/api/public/contact-directory/', {
    key: 'published-hospital-contacts',
    lazy: true,
    timeout: 4000,
    transform: document => toEditorBlocks(document),
  })
}

// Private editor data must never share the public directory's cache key.
export function useContactDraft() {
  return useFetch('/api/cms/contact-directory/', {
    key: 'editor-contact-draft',
    server: false,
    retry: 0,
    transform: response => toEditorBlocks({ schemaVersion: 2, blocks: response.draft ? [response.draft] : [] }),
  })
}
