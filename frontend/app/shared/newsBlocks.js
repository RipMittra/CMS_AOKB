import { defaultNewsItems, linkNewsPages } from './news.js'

export function hasNews(blocks) {
  return blocks.some(block => !block.hidden && (block.type === 'news' || hasNews(block.children ?? [])))
}

export function homeNewsItems(blocks) {
  for (const block of blocks) {
    if (block.hidden) continue
    if (block.type === 'news' && !['selected', 'archive'].includes(block.settings?.newsMode)) {
      return Array.isArray(block.settings?.items) ? block.settings.items : defaultNewsItems
    }
    const items = homeNewsItems(block.children ?? [])
    if (items) return items
  }
  return null
}

export function withNews(blocks, items, homeItems = null) {
  return blocks.map(block => {
    if (block.type === 'news') {
      const settings = block.settings ?? {}
      if (settings.newsMode === 'selected') {
        const ids = new Set(Array.isArray(settings.selectedNewsIds) ? settings.selectedNewsIds : [])
        return { ...block, settings: { ...settings, items: linkNewsPages(items ?? []).filter(item => ids.has(item.id)) } }
      }
      const localItems = Array.isArray(settings.items) ? settings.items : defaultNewsItems
      const source = items ?? (localItems === homeItems ? homeItems : null)
      return source ? { ...block, settings: { ...settings, items: linkNewsPages(source) } } : block
    }
    return block.children?.length ? { ...block, children: withNews(block.children, items, homeItems) } : block
  })
}
