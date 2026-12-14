import { DOMAIN_BLOCK_DEFINITIONS } from '../../../../shared/blocks/domain.js'
import Contacts from './Contacts.vue'
import ContactDirectory from './ContactDirectory.vue'
import ContactMap from './ContactMap.vue'
export const contactsRenderer = Object.freeze({ type: DOMAIN_BLOCK_DEFINITIONS.contacts.rendererKey, component: Contacts })
export const contactDirectoryRenderer = Object.freeze({ type: DOMAIN_BLOCK_DEFINITIONS.contactDirectory.rendererKey, component: ContactDirectory, getProps: block => ({ settings: block.settings ?? {}, blockId: block.id }) })
export const contactMapRenderer = Object.freeze({ type: DOMAIN_BLOCK_DEFINITIONS.contactMap.rendererKey, component: ContactMap })
