import { toEditorBlocks } from '~/shared/pageDocument.js'

export function usePublishedContacts() {
  return useFetch('/_cms-public/page', {
    query:{path:'/contacts/'},
    key: 'published-hospital-contacts',
    lazy: true,
    timeout: 4000,
    transform: page => toEditorBlocks(page.content),
  })
}
