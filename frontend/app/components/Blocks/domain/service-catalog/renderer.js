import { DOMAIN_BLOCK_DEFINITIONS } from '../../../../shared/blocks/domain.js'
import ServiceCatalog from './ServiceCatalog.vue'
export const serviceCatalogRenderer = Object.freeze({ type: DOMAIN_BLOCK_DEFINITIONS.serviceCatalog.rendererKey, component: ServiceCatalog, getProps: block => ({ settings: block.settings ?? {}, blockId: block.id }) })
