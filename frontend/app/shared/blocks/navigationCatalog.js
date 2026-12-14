import { boundedString } from './validation.js'
import { validBasicSettings } from './basic.js'
import { validDirectoryLink } from './directoryLink.js'

/** Rendering contract v1. Records use stable IDs; source adapters can supply this tree later. */
export function catalogEntries(block) {
  return (block.children ?? []).filter(row => row.type === 'catalogEntry' && !row.hidden)
}
export function catalogDetails(entry) {
  return (entry?.children ?? []).filter(row => row.type === 'catalogDetail' && !row.hidden)
}
export function catalogContent(entry) {
  return (entry?.children ?? []).filter(row => row.type !== 'catalogDetail' && !row.hidden)
}
export function resolveCatalogSelection(block, selection = {}) {
  const entries = catalogEntries(block)
  const entry = entries.find(row => row.id === selection.entry) ?? entries[0] ?? null
  const detail = catalogDetails(entry).find(row => row.id === selection.detail) ?? null
  return { entry, detail, tab: detail || selection.tab === 'items' ? 'items' : 'description' }
}
export function catalogQueryKeys(id) {
  return { entry:`catalog-${id}`, tab:`catalog-${id}-tab`, detail:`catalog-${id}-detail` }
}
export function validCatalogSettings(type, settings = {}) {
  if (!['catalog','catalogEntry','catalogDetail'].includes(type)) return true
  if (!settings || typeof settings !== 'object' || Array.isArray(settings)) return false
  for (const key of ['title','descriptionLabel','collectionLabel']) {
    if (key in settings && !boundedString(settings[key], 300)) return false
  }
  if (['catalogEntry','catalogDetail'].includes(type) && !validDirectoryLink(settings)) return false
  return (!('source' in settings) || settings.source === 'inline') &&
    (!('formatVersion' in settings) || settings.formatVersion === 1) &&
    (!('searchable' in settings) || typeof settings.searchable === 'boolean')
}

// The navigation catalog is a structural block, not a medical database adapter.
// Direct historical settings API differs from the insertion factory.
export const CATALOG_CONTENT_TYPES = Object.freeze(['heading','text','image','list','button','divider','table','documents','employees','contactDirectory','contactMap','section','columns2','columns3','textImage','tabs'])
const legacyDefaults = () => ({ title: 'Новый блок', description: '' })
const define = (type, title, description, createDefaults, allowedChildren, catalogRole) => Object.freeze({
  type, title, description, category: 'layout', acceptsChildren: true, columns: 1,
  createDefaults, createLegacyDefaults: legacyDefaults, createLayoutSettings: createDefaults,
  createChildren: () => [], allowedChildren, catalogRole,
  // The legacy section-field check only checks the object shape; tree validation
  // reports catalog-specific errors before nesting checks, just as before.
  validateSettings: validBasicSettings,
  treeValidation: Object.freeze({ validate: settings => validCatalogSettings(type, settings), message: 'invalid catalog settings', beforeNesting: true }),
  requiresParent: catalogRole !== 'root',
  rendererKey: type, editorKey: type, renderMode: catalogRole === 'root' ? 'catalog' : 'grid',
})
export const NAVIGATION_CATALOG_DEFINITIONS = Object.freeze({
  catalog: define('catalog', 'Каталог с боковым меню', 'Каталог с боковым меню и списком разделов.',
    () => ({ title:'Каталог', descriptionLabel:'Описание', collectionLabel:'Записи', searchable:true, source:'inline', formatVersion:1 }),
    () => ['catalogEntry'], 'root'),
  catalogEntry: define('catalogEntry', 'Запись каталога / центр', 'Отдельная запись каталога, например центр.',
    () => ({ title:'Новая запись' }),
    basic => [...basic,'employees','contactDirectory','contactMap','section','catalogDetail'], 'entry'),
  catalogDetail: define('catalogDetail', 'Вложенная запись / отделение', 'Подраздел внутри записи, например отделение.',
    () => ({ title:'Новая вложенная запись' }),
    basic => [...basic,'employees','contactDirectory','contactMap','section','textImage'], 'detail'),
})
export function isNavigationCatalogType(type) {
  return Object.hasOwn(NAVIGATION_CATALOG_DEFINITIONS, type)
}
export function createCatalogLayout(type, id) {
  const contract = NAVIGATION_CATALOG_DEFINITIONS[type]
  return { id, type, name: contract.title, schemaVersion: 1, settings: contract.createLayoutSettings(), children: contract.createChildren(id) }
}
