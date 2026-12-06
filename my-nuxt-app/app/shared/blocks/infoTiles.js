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
