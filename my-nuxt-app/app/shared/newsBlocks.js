export function hasNews(blocks) {
  return blocks.some(block => !block.hidden && (block.type === 'news' || hasNews(block.children ?? [])))
}

export function withNews(blocks, items) {
  return blocks.map(block => {
    if (block.type === 'news') {
      const settings = block.settings ?? {}
      if (settings.newsMode === 'selected') {
        const ids = new Set(Array.isArray(settings.selectedNewsIds) ? settings.selectedNewsIds : [])
        return { ...block, settings: { ...settings, items: (items ?? []).filter(item => ids.has(item.id)) } }
      }
      return items ? { ...block, settings: { ...settings, items } } : block
    }
    return block.children?.length ? { ...block, children: withNews(block.children, items) } : block
  })
}
