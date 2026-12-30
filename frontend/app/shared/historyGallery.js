// Older history pages split a single album into separate rows of columns.
// Keep the original groups addressable while editing the page structure.
export function historyGalleryRows(blocks, editing = false) {
  const result = []
  let album
  for (const block of blocks) {
    if (block.hidden) continue
    const photos = (block.children ?? []).filter(child => !child.hidden)
    const row = ['columns2', 'columns3'].includes(block.type)
      && (!block.settings?.presentation || block.settings.presentation === 'gallery')
      && photos.every(child => child.type === 'image')
    const single = block.type === 'image' && !editing
    if (!row && !single) {
      album = null
      result.push(block)
      continue
    }
    if (row && !photos.length && !editing) continue
    if (!album || editing) {
      album = single
        ? { id: 'gallery-' + block.id, type: 'columns3', settings: { presentation: 'gallery' }, children: [] }
        : { ...block, settings: { ...block.settings, presentation: 'gallery' }, children: [] }
      result.push(album)
    }
    album.children.push(...(single ? [block] : photos))
  }
  return result
}
