export const TILE_SIZES = Object.freeze({
  compact: 'Компактный',
  normal: 'Обычный',
  large: 'Крупный',
})

export const TILE_COLORS = Object.freeze({
  backgroundColor: { label: 'Фон', fallback: '#ffffff' },
  textColor: { label: 'Текст', fallback: '#23313e' },
  accentColor: { label: 'Акцент', fallback: '#17679b' },
})

export function tileItems(settings) {
  return Array.isArray(settings.items) ? settings.items : []
}

export function tileCategories(items) {
  return [...new Set(items.map(item => item.category?.trim()).filter(Boolean))]
}
export function filterTiles(items, query = '', category = '') {
  const term = query.trim().toLocaleLowerCase('ru')
  return items.filter(item => (!category || item.category?.trim() === category) &&
    (!term || [item.title,item.description].some(value => String(value ?? '').toLocaleLowerCase('ru').includes(term))))
}

// The optional list presentation uses the same inline items, not a medical directory.
export function groupedTileList(items, query = '', category = '') {
  const normalize = value => String(value ?? '').trim().toLocaleLowerCase('ru').replaceAll('ё', 'е')
  const words = normalize(query).split(/\s+/).filter(Boolean)
  const groups = new Map()
  for (const item of items) {
    if (!item || typeof item.title !== 'string' || !item.title.trim()) continue
    const name = typeof item.category === 'string' ? item.category.trim() : ''
    if (category && name !== category) continue
    const haystack = normalize([item.title, item.description, name].join(' '))
    if (!words.every(word => haystack.includes(word))) continue
    if (!groups.has(name)) groups.set(name, { name, items: [] })
    groups.get(name).items.push(item)
  }
  return [...groups.values()]
}

export function safeTileUrl(value, internalOnly = false) {
  if(typeof value!=='string' || /[\\\u0000-\u001f\u007f]/.test(value))return ''
  const url=value.trim()
  if(url.startsWith('/') && !url.startsWith('//'))return url
  if(internalOnly)return ''
  try {
    const parsed=new URL(url)
    return ['http:','https:'].includes(parsed.protocol) && !parsed.username && !parsed.password ? parsed.href : ''
  } catch { return '' }
}

export function tileGrid(settings) {
  const columns = Math.round(Number(settings.columns)) || 3
  return {
    columns: Math.min(4, Math.max(1, columns)),
    size: Object.hasOwn(TILE_SIZES, settings.tileSize) ? settings.tileSize : 'normal',
  }
}

export function tileColor(tile, key) {
  const value = tile[key]
  return /^#[0-9a-f]{6}$/i.test(value) ? value : TILE_COLORS[key].fallback
}
