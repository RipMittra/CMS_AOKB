import { DOMAIN_BLOCK_DEFINITIONS } from '../../../../shared/blocks/domain.js'
import News from './News.vue'
export const newsRenderer = Object.freeze({ type: DOMAIN_BLOCK_DEFINITIONS.news.rendererKey, component: News })
