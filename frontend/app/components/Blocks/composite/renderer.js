import { buildRegistry } from '../../../shared/blocks/registry.js'
import { COMPOSITE_BLOCK_DEFINITIONS } from '../../../shared/blocks/composite.js'
import ContentTabs from './tabs/ContentTabs.vue'

const renderers = buildRegistry(Object.values(COMPOSITE_BLOCK_DEFINITIONS).map(contract =>
  Object.freeze({ type: contract.rendererKey, mode: contract.renderMode,
    ...(contract.renderMode === 'tabs' ? { component: ContentTabs } : {}),
  }),
), { label: 'composite renderers', expectedKeys: Object.values(COMPOSITE_BLOCK_DEFINITIONS).map(contract => contract.rendererKey) })

export function getCompositeRenderer(type) {
  return typeof type === 'string' && Object.hasOwn(renderers, type) ? renderers[type] : null
}
