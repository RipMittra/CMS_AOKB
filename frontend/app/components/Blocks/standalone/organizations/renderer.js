import { STANDALONE_BLOCK_DEFINITIONS } from '../../../../shared/blocks/standalone.js'
import Organizations from './Organizations.vue'
export const organizationsRenderer = Object.freeze({ type: STANDALONE_BLOCK_DEFINITIONS.organizations.rendererKey, component: Organizations, getProps: (block) => ({ title: block.settings?.title, description: block.settings?.description, items: block.settings?.items ?? [], itemsPerView: block.settings?.itemsPerView ?? 4 }) })
