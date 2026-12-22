import { linkNewsPages } from '~/shared/news.js'
import { homeNewsItems } from '~/shared/newsBlocks.js'
import { toEditorBlocks } from '~/shared/pageDocument.js'

export async function usePublicNews() {
  const request = useRequestFetch()
  const { data, error } = await useAsyncData('public-news-pages', async () => {
    const directory = await request('/api/public/news/', { retry: 0 })
    if (Array.isArray(directory.items)) return linkNewsPages(directory.items)

    const home = await request('/_cms-public/page', { query: { path: '/' }, retry: 0 })
    return linkNewsPages(homeNewsItems(toEditorBlocks(home.content)) ?? [])
  })
  if (error.value) {
    throw createError({ statusCode: 503, statusMessage: 'Новости временно недоступны' })
  }
  return data
}
