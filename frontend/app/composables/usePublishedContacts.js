import { toEditorBlocks } from '~/shared/pageDocument.js'

export function usePublishedContacts() {
  return useFetch('/api/public/contact-directory/', {
    key: 'published-hospital-contacts',
    lazy: true,
    timeout: 4000,
    transform: document => toEditorBlocks(document),
  })
}
