import { COMPOSITE_BLOCK_DEFINITIONS } from '../../../shared/blocks/composite.js'
import LayoutSettings from './LayoutSettings.vue'
import SectionSettings from './SectionSettings.vue'
import TabsSettings from './tabs/TabsSettings.vue'

export const compositeEditors = Object.values(COMPOSITE_BLOCK_DEFINITIONS).map(contract => Object.freeze({
  type: contract.editorKey,
  component: contract.type === 'tabs' ? TabsSettings : contract.type === 'section' ? SectionSettings : LayoutSettings,
  ...(contract.type === 'tabs' ? { getProps: ({ block }) => ({ block }) } : {}),
}))
