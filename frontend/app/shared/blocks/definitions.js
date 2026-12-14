import { NAVIGATION_CATALOG_DEFINITIONS } from './navigationCatalog.js'
import { COMPOSITE_BLOCK_DEFINITIONS } from './composite.js'
import { STANDALONE_BLOCK_DEFINITIONS } from './standalone.js'
import { DOMAIN_BLOCK_DEFINITIONS } from './domain.js'
import { VISUAL_BLOCK_DEFINITIONS } from './visual.js'
import { UTILITY_BLOCK_DEFINITIONS } from './utility.js'
import { BASIC_BLOCK_DEFINITIONS } from './basic.js'
import { DOCUMENTS_DEFINITION } from './documents.js'

import { buildRegistry } from './registry.js'

// One canonical registry. Declaration order preserves the historical ALLOWED_TYPES order.
export const BLOCK_DEFINITIONS = buildRegistry([
  BASIC_BLOCK_DEFINITIONS.heading,
  BASIC_BLOCK_DEFINITIONS.text,
  BASIC_BLOCK_DEFINITIONS.image,
  UTILITY_BLOCK_DEFINITIONS.list,
  UTILITY_BLOCK_DEFINITIONS.button,
  UTILITY_BLOCK_DEFINITIONS.divider,
  COMPOSITE_BLOCK_DEFINITIONS.container,
  VISUAL_BLOCK_DEFINITIONS.infoTiles,
  VISUAL_BLOCK_DEFINITIONS.hero,
  VISUAL_BLOCK_DEFINITIONS.demoBanner,
  DOMAIN_BLOCK_DEFINITIONS.services,
  DOMAIN_BLOCK_DEFINITIONS.news,
  DOMAIN_BLOCK_DEFINITIONS.departments,
  DOMAIN_BLOCK_DEFINITIONS.contacts,
  VISUAL_BLOCK_DEFINITIONS.slider,
  DOMAIN_BLOCK_DEFINITIONS.employees,
  STANDALONE_BLOCK_DEFINITIONS.organizations,
  STANDALONE_BLOCK_DEFINITIONS.infpanel,
  STANDALONE_BLOCK_DEFINITIONS.statistic,
  STANDALONE_BLOCK_DEFINITIONS.awards,
  DOMAIN_BLOCK_DEFINITIONS.serviceCatalog,
  UTILITY_BLOCK_DEFINITIONS.table,
  DOCUMENTS_DEFINITION,
  DOMAIN_BLOCK_DEFINITIONS.contactDirectory,
  DOMAIN_BLOCK_DEFINITIONS.contactMap,
  NAVIGATION_CATALOG_DEFINITIONS.catalog,
  NAVIGATION_CATALOG_DEFINITIONS.catalogEntry,
  NAVIGATION_CATALOG_DEFINITIONS.catalogDetail,
  COMPOSITE_BLOCK_DEFINITIONS.section,
  COMPOSITE_BLOCK_DEFINITIONS.columns2,
  COMPOSITE_BLOCK_DEFINITIONS.columns3,
  COMPOSITE_BLOCK_DEFINITIONS.textImage,
  COMPOSITE_BLOCK_DEFINITIONS.cardGroup,
  COMPOSITE_BLOCK_DEFINITIONS.card,
  COMPOSITE_BLOCK_DEFINITIONS.tabs,
], { label: 'block definitions', expectedKeys: [
  ...Object.keys(BASIC_BLOCK_DEFINITIONS), ...Object.keys(UTILITY_BLOCK_DEFINITIONS),
  ...Object.keys(VISUAL_BLOCK_DEFINITIONS), ...Object.keys(DOMAIN_BLOCK_DEFINITIONS),
  ...Object.keys(STANDALONE_BLOCK_DEFINITIONS), ...Object.keys(COMPOSITE_BLOCK_DEFINITIONS),
  ...Object.keys(NAVIGATION_CATALOG_DEFINITIONS), DOCUMENTS_DEFINITION.type,
] })
export const BLOCK_TYPES = Object.freeze(Object.keys(BLOCK_DEFINITIONS))

export function getBlockContract(type) {
  return typeof type === 'string' && Object.hasOwn(BLOCK_DEFINITIONS, type) ? BLOCK_DEFINITIONS[type] : null
}

// Compatibility projection, not a second source of definitions.
export const LEGACY_CORE_TYPES = Object.freeze(['heading', 'text', 'image', 'container', 'infoTiles'])
export const CORE_BLOCK_DEFINITIONS = Object.freeze(Object.fromEntries(LEGACY_CORE_TYPES.map(type => [type, getBlockContract(type)])))

export function getCoreBlockDefinition(type) {
  return typeof type === 'string' && Object.hasOwn(CORE_BLOCK_DEFINITIONS, type) ? getBlockContract(type) : null
}

export function getCoreBlockDefinitions() {
  return LEGACY_CORE_TYPES.map(getBlockContract)
}

export function createDefinedBlock(type, id) {
  const definition = getCoreBlockDefinition(type)
  if (!definition) throw new Error(`Unknown core block type: ${type}`)
  if (typeof id !== 'string' || !id.trim()) throw new Error('Block id must be non-empty')
  return {
    id,
    type,
    name: definition.title,
    schemaVersion: 1,
    settings: structuredClone(definition.defaults),
    ...(definition.acceptsChildren ? { children: [] } : {}),
  }
}

/** Validate only new core types. Other legacy types remain untouched. */
export function validateCoreBlock(block) {
  const definition = getCoreBlockDefinition(block?.type)
  if (!definition) return { valid: true, errors: [], recognized: false }
  const errors = []
  const settings = block.settings
  if (!settings || typeof settings !== 'object' || Array.isArray(settings)) {
    return { valid: false, errors: ['settings: expected object'], recognized: true }
  }
  if (block.children !== undefined && !definition.acceptsChildren) {
    errors.push('children: only container accepts nested blocks')
  }
  if (definition.acceptsChildren && block.children !== undefined && !Array.isArray(block.children)) {
    errors.push('children: expected array')
  }
  for (const field of definition.fields) {
    const value = settings[field.path]
    if (value === undefined || value === null) continue // legacy blocks may omit new fields
    if (field.control === 'number') {
      if (typeof value !== 'number' || !Number.isFinite(value) || value < field.min || value > field.max) {
        errors.push(`${field.path}: expected number from ${field.min} to ${field.max}`)
      }
    } else if (field.control === 'collection') {
      if (!Array.isArray(value)) errors.push(`${field.path}: expected array`)
    } else if (field.control === 'select') {
      if (!field.options.includes(value)) errors.push(`${field.path}: invalid option`)
    } else if (typeof value !== 'string') {
      errors.push(`${field.path}: expected string`)
    }
  }
  return { valid: errors.length === 0, errors, recognized: true }
}

/** Check the entire tree while preserving compatibility with legacy types. */
export function validateCoreBlocksInTree(blocks) {
  const errors = []
  function walk(nodes, path = 'blocks') {
    if (!Array.isArray(nodes)) { errors.push(`${path}: expected array`); return }
    nodes.forEach((block, index) => {
      const at = `${path}[${index}]`
      const result = validateCoreBlock(block)
      for (const error of result.errors) errors.push(`${at}: ${error}`)
      if (Array.isArray(block?.children)) walk(block.children, `${at}.children`)
    })
  }
  walk(blocks)
  return { valid: errors.length === 0, errors }
}

/** Complete settings for new blocks, independently of the old settings-only API. */
export function createContractDefaults(type) {
  return getBlockContract(type)?.createDefaults?.() ?? null
}
