import { buildRegistry } from '../../../shared/blocks/registry.js'
import { NAVIGATION_CATALOG_DEFINITIONS } from '../../../shared/blocks/navigationCatalog.js'
import NavigationCatalog from './NavigationCatalog.vue'

const renderers = buildRegistry(Object.values(NAVIGATION_CATALOG_DEFINITIONS).map(contract =>
  Object.freeze({ type: contract.rendererKey, mode: contract.renderMode,
    ...(contract.renderMode === 'catalog' ? { component: NavigationCatalog } : {}),
  }),
), { label: 'catalog renderers', expectedKeys: Object.values(NAVIGATION_CATALOG_DEFINITIONS).map(contract => contract.rendererKey) })

export function getCatalogRenderer(type) {
  return typeof type === 'string' && Object.hasOwn(renderers, type) ? renderers[type] : null
}
