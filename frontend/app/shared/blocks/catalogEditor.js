import { allowedChildren } from './layouts.js'

// The same content palette applies to descriptions of centers and departments.
import { CATALOG_CONTENT_TYPES } from './navigationCatalog.js'
export { CATALOG_CONTENT_TYPES } from './navigationCatalog.js'

export function catalogLocation(blocks, id, path = []) {
  for (const block of blocks) {
    const next = [...path,block]
    if (block.id === id) return next
    const found = catalogLocation(block.children ?? [],id,next)
    if (found.length) return found
  }
  return []
}

export function catalogContext(blocks, id) {
  const path = catalogLocation(blocks,id)
  const catalog = path.find(row => row.type === 'catalog')
  return {path,catalog,entry:path.find(row => row.type === 'catalogEntry'),detail:path.find(row => row.type === 'catalogDetail'),locked:path.some(row => row.locked)}
}

export function catalogAllowedChildren(blocks, parentId) {
  if (!parentId) return null
  const {path,catalog} = catalogContext(blocks,parentId)
  const parent = path.at(-1)
  const types = allowedChildren(parent?.type)
  if (!catalog || parent?.type === 'catalog') return types
  return types.filter(type => CATALOG_CONTENT_TYPES.includes(type) || (parent?.type === 'catalogEntry' && type === 'catalogDetail'))
}

export function catalogLabels(catalog) {
  const centers = catalog?.settings?.preset === 'centers' || catalog?.name === 'Центры и отделения'
  if (catalog?.settings?.preset === 'departments') return {entry:'подразделение',entries:'Подразделения',addEntry:'Добавить подразделение',detail:'отделение',details:'Отделения',addDetail:'Добавить отделение'}
  return centers
    ? {entry:'центр',entries:'Центры',addEntry:'Добавить центр',detail:'отделение',details:'Отделения',addDetail:'Добавить отделение'}
    : {entry:'запись',entries:'Записи',addEntry:'Добавить запись',detail:'вложенную запись',details:catalog?.settings?.collectionLabel || 'Вложенные записи',addDetail:'Добавить вложенную запись'}
}
