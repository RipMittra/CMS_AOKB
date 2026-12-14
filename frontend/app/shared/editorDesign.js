import { getLayoutDefinition } from './blocks/layouts.js'
const BLOCK_ICONS = {
  heading: 'heading',
  text: 'align-left',
  image: 'photo',
  table: 'table',
  list: 'list',
  button: 'link',
  divider: 'separator',
  container: 'box',
  section: 'layout-rows',
  columns2: 'columns-2',
  columns3: 'columns-3',
  textImage: 'photo-plus',
  cardGroup: 'layout-grid',
  card: 'id',
  tabs: 'folders',
  infoTiles: 'apps',
  hero: 'layout-navbar',
  demoBanner: 'layout-navbar',
  services: 'navigation',
  news: 'news',
  departments: 'building-hospital',
  contacts: 'phone',
  contactDirectory: 'address-book',
  contactMap: 'map-pin',
  slider: 'slideshow',
  employees: 'users',
  organizations: 'building',
  infpanel: 'info-circle',
  statistic: 'chart-bar',
  awards: 'award',
}

export function blockIcon(type) {
  return `i-tabler-${BLOCK_ICONS[type] ?? 'box'}`
}
export const STYLE_PRESETS = {
  plain: { label:'Обычная', values:{ backgroundColor:'#FFFFFF', textColor:'#313B48', borderRadius:0, padding:24, shadow:'none' } },
  soft: { label:'На светлом фоне', values:{ backgroundColor:'#F4F5F7', textColor:'#313B48', borderRadius:12, padding:24, shadow:'none' } },
  accent: { label:'Акцентная', values:{ backgroundColor:'#313B48', textColor:'#FFFFFF', borderRadius:12, padding:24, shadow:'soft' } },
}
export function applyStylePreset(settings, key) {
  const preset = STYLE_PRESETS[key]
  if (!preset) throw new Error('Неизвестный вариант оформления')
  const next = { ...settings, ...preset.values }
  for (const side of ['Top','Right','Bottom','Left']) next[`padding${side}`] = preset.values.padding
  return next
}
export function blockPath(blocks, id, path = []) {
  for (const block of blocks) {
    const next = [...path, { id:block.id, title:block.settings?.title || block.name || block.type }]
    if (block.id === id) return next
    const found = blockPath(block.children ?? [], id, next)
    if (found.length) return found
  }
  return []
}
export function blockCategory(type) {
  if (getLayoutDefinition(type)) return 'Структура страницы'
  if (['heading','text','image','list','button','divider','table'].includes(type)) return 'Текст и оформление'
  if (['contacts','contactDirectory','contactMap'].includes(type)) return 'Контакты и адреса'
  if (['serviceCatalog','services','departments','employees','organizations'].includes(type)) return 'Услуги и подразделения'
  return 'Информационные секции'
}

export const BLOCK_CATEGORIES = [
  'Текст и оформление',
  'Структура страницы',
  'Услуги и подразделения',
  'Контакты и адреса',
  'Информационные секции',
]

export function matchesBlockSearch(block, query) {
  const normalize = value => value.toLocaleLowerCase('ru').replaceAll('ё', 'е')
  const searchable = normalize(`${block.title} ${block.description ?? ''}`)
  return normalize(query).trim().split(/\s+/).every(word => searchable.includes(word))
}

