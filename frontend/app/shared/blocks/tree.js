/** Pure tree operations. Existing flat pages remain valid. */
import { LAYOUTS, allowedChildren, validTable } from './layouts.js'
import { validSectionFields } from '../sectionFields.js'
import { validCatalogSettings } from './navigationCatalog.js'
import { CATALOG_CONTENT_TYPES, catalogAllowedChildren } from './catalogEditor.js'
export const BLOCK_SCHEMA_VERSION = 1
export const MAX_BLOCK_DEPTH = 5
export const CORE_TYPES = ['heading', 'text', 'image', 'container', 'infoTiles']
export const ALLOWED_TYPES = ['heading', 'text', 'image', 'list', 'button', 'divider', 'container', 'infoTiles', 'hero', 'demoBanner', 'services', 'news', 'departments', 'contacts', 'slider', 'employees', 'organizations', 'infpanel', 'statistic', 'awards']
export const CHILD_TYPES = ['heading', 'text', 'image', 'list', 'button', 'divider', 'container']
ALLOWED_TYPES.push('documents', 'serviceCatalog', 'table', 'contactDirectory', 'contactMap', ...Object.keys(LAYOUTS).filter(t => t !== 'container'))

export function isBlock(value) {
  return !!value && typeof value === 'object' && !Array.isArray(value)
    && typeof value.id === 'string' && value.id.length > 0
    && typeof value.type === 'string' && value.type.length > 0
    && (!('children' in value) || Array.isArray(value.children))
}

export function validateBlockTree(blocks, { maxDepth = MAX_BLOCK_DEPTH, maxBlocks = 1000 } = {}) {
  const errors = []
  const seen = new Set()
  let count = 0
  let serviceCatalogs=0
  function visit(nodes, depth, path, parentType = null, catalogScope = false) {
    if (!Array.isArray(nodes)) { errors.push(`${path}: expected array`); return }
    if (depth > maxDepth) { errors.push(`${path}: max depth exceeded`); return }
    for (let i = 0; i < nodes.length; i++) {
      const node = nodes[i]
      const at = `${path}[${i}]`
      if (!isBlock(node)) { errors.push(`${at}: invalid block`); continue }
      if (node.settings !== undefined && (!node.settings || typeof node.settings !== 'object' || Array.isArray(node.settings))) errors.push(`${at}: invalid settings`)
      if (!ALLOWED_TYPES.includes(node.type)) errors.push(`${at}: unknown block type`)
      if(node.type==='serviceCatalog' && (depth!==0 || ++serviceCatalogs>1))errors.push(`${at}: only one service catalog at page root is allowed`)
      if (catalogScope && ![...CATALOG_CONTENT_TYPES,'catalogEntry','catalogDetail'].includes(node.type)) errors.push(`${at}: type not allowed inside catalog`)
      if (!validSectionFields(node.type,node.settings)) errors.push(`${at}: invalid section fields`)
      if (!validCatalogSettings(node.type,node.settings)) errors.push(`${at}: invalid catalog settings`)
      if (!parentType && ['catalogEntry','catalogDetail'].includes(node.type)) errors.push(`${at}: catalog record requires a parent`)
      if (parentType && !allowedChildren(parentType).includes(node.type)) errors.push(`${at}: type not allowed inside container`)
      if (node.children?.length && !LAYOUTS[node.type]) errors.push(`${at}: only container accepts children`)
      if (node.type === 'table' && !validTable(node.settings)) errors.push(`${at}: invalid table`)
      if (node.type === 'contactDirectory') {
        const entries = node.settings?.entries
        if (!Array.isArray(entries) || entries.length > 100 || entries.some(entry =>
          !entry || typeof entry !== 'object' || Array.isArray(entry) ||
          ['name', 'address', 'hours', 'phone'].some(key =>
            typeof entry[key] !== 'string' || entry[key].length > 500,
          ) || ('inHeader' in entry && typeof entry.inHeader !== 'boolean'),
        )) errors.push(`${at}: invalid contact directory`)
        if ('siteContacts' in (node.settings ?? {}) && typeof node.settings.siteContacts !== 'boolean') {
          errors.push(`${at}: invalid site contacts flag`)
        }
      }
      if (node.type === 'contactMap' && ['title', 'address', 'mapUrl', 'routeUrl'].some(key =>
        typeof node.settings?.[key] !== 'string' || node.settings[key].length > 2048,
      )) errors.push(`${at}: invalid contact map settings`)
      if (seen.has(node.id)) errors.push(`${at}: duplicate id ${node.id}`)
      seen.add(node.id)
      if (++count > maxBlocks) { errors.push('max blocks exceeded'); return }
      if (node.children?.length) visit(node.children, depth + 1, `${at}.children`, node.type, catalogScope || node.type === 'catalog')
    }
  }
  visit(blocks, 0, 'blocks')
  return { valid: errors.length === 0, errors, count }
}

export function normalizeBlockTree(blocks) {
  if (!Array.isArray(blocks)) return []
  return blocks.map(block => {
    const normalized = { ...block, settings: { ...(block.settings ?? {}) } }
    if (Array.isArray(block.children)) normalized.children = normalizeBlockTree(block.children)
    return normalized
  })
}

export function findBlock(blocks, id) {
  for (const block of blocks) {
    if (block.id === id) return block
    const found = findBlock(block.children ?? [], id)
    if (found) return found
  }
  return null
}

export function insertBlock(blocks, block, parentId = null, index = undefined) {
  if (!isBlock(block)) throw new Error('Invalid block')
  if (findBlock(blocks, block.id)) throw new Error(`Duplicate block id: ${block.id}`)
  const result = structuredClone(blocks)
  const parent = parentId === null ? null : findBlock(result, parentId)
  if (parentId !== null && (!parent || !LAYOUTS[parent.type])) {
    throw new Error('Parent must be a container')
  }
  const target = parent ? (parent.children ??= []) : result
  const position = index === undefined ? target.length : Math.max(0, Math.min(index, target.length))
  target.splice(position, 0, structuredClone(block))
  const validation = validateBlockTree(result)
  if (!validation.valid) throw new Error(validation.errors.join('; '))
  return result
}

export function removeBlock(blocks, id) {
  const result = structuredClone(blocks)
  function remove(nodes) {
    const i = nodes.findIndex(node => node.id === id)
    if (i >= 0) { nodes.splice(i, 1); return true }
    return nodes.some(node => Array.isArray(node.children) && remove(node.children))
  }
  return { blocks: result, removed: remove(result) }
}

export function moveBlock(blocks, id, parentId = null, index = undefined) {
  const block = findBlock(blocks, id)
  if (!block) throw new Error('Block not found')
  if (parentId === id || (parentId !== null && findBlock(block.children ?? [], parentId))) {
    throw new Error('Cannot move block into itself or descendant')
  }
  const { blocks: without, removed } = removeBlock(blocks, id)
  if (!removed) throw new Error('Block not found')
  return insertBlock(without, block, parentId, index)
}

export function getMoveDestinations(blocks, id) {
  function locate(nodes, parentId = null, locked = false) {
    for (const node of nodes) {
      const isLocked = locked || node.locked
      if (node.id === id) return { node, parentId, isLocked }
      const found = locate(node.children ?? [], node.id, isLocked)
      if (found) return found
    }
    return null
  }
  const source = locate(blocks)
  if (!source || source.isLocked) return []

  function subtreeHeight(node) {
    return Math.max(0, ...(node.children ?? []).map(child => 1 + subtreeHeight(child)))
  }
  const height = subtreeHeight(source.node)
  const destinations = source.parentId === null || ['catalogEntry','catalogDetail'].includes(source.node.type)
    ? [] : [{ parentId: null, label: 'Верхний уровень страницы' }]

  function collect(nodes, depth, path) {
    for (const [index, node] of nodes.entries()) {
      if (node.locked || node.id === id || !LAYOUTS[node.type]) continue
      const title = node.settings?.title?.trim?.() || node.name || LAYOUTS[node.type].title
      const nextPath = [...path, `${index + 1}. ${title}`]
      if (node.id !== source.parentId && depth + 1 + height <= MAX_BLOCK_DEPTH &&
          catalogAllowedChildren(blocks,node.id).includes(source.node.type)) {
        destinations.push({ parentId: node.id, label: nextPath.join(' / ') })
      }
      collect(node.children ?? [], depth + 1, nextPath)
    }
  }
  collect(blocks, 0, [])
  return destinations
}

export function createCoreBlock(type, id) {
  if (!CORE_TYPES.includes(type)) throw new Error(`Unknown core type: ${type}`)
  const defaults = {
    heading: { text: 'Новый заголовок', level: 'h2', align: 'left' },
    text: { title: '', description: '' },
    image: { src: '', alt: '', caption: '' },
    container: { layout: 'grid', columns: 2, gap: 16 },
    infoTiles: { title: '', description: '', items: [] },
  }
  return {
    id, type, name: { heading: 'Заголовок', text: 'Текст', image: 'Изображение', container: 'Контейнер', infoTiles: 'Карточки' }[type],
    schemaVersion: BLOCK_SCHEMA_VERSION,
    settings: structuredClone(defaults[type]),
    ...(type === 'container' ? { children: [] } : {}),
  }
}

