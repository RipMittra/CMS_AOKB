import { getCoreMetadata } from './catalog.js'
import { getBlockContract } from './definitions.js'
import { LAYOUTS } from './layouts.js'

export function getLeafMetadata(type) {
  const contract = getBlockContract(type)
  if (contract?.createDefaults && !contract.acceptsChildren) return { title: contract.title, description: contract.description }
  return null
}

export function getBlockMetadata(type) {
  if (Object.hasOwn(LAYOUTS, type) && type !== 'container') return { ...LAYOUTS[type], category: 'layout', acceptsChildren: true }
  if (type === 'container') return getCoreMetadata(type)
  const leaf = getLeafMetadata(type)
  if (!leaf) return null
  const core = getCoreMetadata(type)
  return core ? { ...leaf, ...core } : leaf
}

// Порядок сохранён таким же, как в палитре до рефакторинга.
const paletteOrder = [
  'catalog', 'catalogEntry', 'catalogDetail', 'table', 'section', 'columns2', 'columns3', 'textImage', 'cardGroup', 'card', 'tabs',
  'serviceCatalog', 'button', 'divider', 'documents',
  'container',
  'text', 'heading', 'image', 'list', 'infoTiles', 'hero', 'demoBanner', 'services', 'news',
  'departments', 'contacts', 'contactDirectory', 'contactMap', 'slider', 'employees', 'organizations',
  'infpanel', 'statistic', 'awards',
]

export function getAvailableBlocks(includeRecords = false) {
  return paletteOrder
    .map((type) => {
      if (!includeRecords && ['catalogEntry','catalogDetail'].includes(type)) return null
      const definition = getBlockMetadata(type)
      if (!definition || definition.availableInPalette === false) return null
      return { type, title: definition.title, description: definition.description ?? getBlockContract(type)?.description ?? 'Содержательный блок для страницы.' }
    })
    .filter(Boolean)
}

// Legacy serviceCatalog stays valid/renderable in old documents, but is no
// longer offered for new pages. The ordinary grouped list is in infoTiles.
export function getInsertableBlocks(includeRecords = false) {
  return getAvailableBlocks(includeRecords).filter(block => block.type !== 'serviceCatalog')
}
