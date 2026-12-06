import { hasNews, withNews } from '~/shared/newsBlocks.js'

export function useNewsPreviewBlocks(blocks) {
  const { data, execute } = useFetch('/api/public/news/', {
    immediate: false, server: false, watch: false, retry: 0,
  })
  watch(() => hasNews(blocks.value), hasBlock => {
    if (hasBlock) void execute()
  }, { immediate: true })
  return computed(() => withNews(blocks.value, data.value?.items))
}
