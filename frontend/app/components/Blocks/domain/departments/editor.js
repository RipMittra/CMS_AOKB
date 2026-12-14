import { DOMAIN_BLOCK_DEFINITIONS } from '../../../../shared/blocks/domain.js'
import DescriptionSettings from '../DescriptionSettings.vue'
export const departmentsEditor = Object.freeze({ type: DOMAIN_BLOCK_DEFINITIONS.departments.editorKey, component: DescriptionSettings, getProps: ({ block }) => ({ blockId: block?.id }) })
