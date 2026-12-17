import { DOMAIN_BLOCK_DEFINITIONS } from '../../../../shared/blocks/domain.js'
import DescriptionSettings from '../DescriptionSettings.vue'
import ContactSettings from './ContactSettings.vue'
import StaticMapSettings from './StaticMapSettings.vue'
export const contactsEditor = Object.freeze({ type: DOMAIN_BLOCK_DEFINITIONS.contacts.editorKey, component: DescriptionSettings, getProps: ({ block }) => ({ blockId: block?.id }) })
export const contactDirectoryEditor = Object.freeze({ type: DOMAIN_BLOCK_DEFINITIONS.contactDirectory.editorKey, component: ContactSettings, getProps: ({ block }) => ({ type: block?.type, blockId: block?.id }) })
export const contactMapEditor = Object.freeze({ type: DOMAIN_BLOCK_DEFINITIONS.contactMap.editorKey, component: StaticMapSettings, getProps: ({ block }) => ({ type: block?.type, blockId: block?.id }) })
