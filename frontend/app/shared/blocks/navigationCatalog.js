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
    if (key in settings && (typeof settings[key] !== 'string' || settings[key].length > 300)) return false
  }
  if (['catalogEntry','catalogDetail'].includes(type) && !validDirectoryLink(settings)) return false
  return (!('source' in settings) || settings.source === 'inline') &&
    (!('formatVersion' in settings) || settings.formatVersion === 1) &&
    (!('searchable' in settings) || typeof settings.searchable === 'boolean')
}
