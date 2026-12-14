import { NAVIGATION_CATALOG_DEFINITIONS } from '../../../shared/blocks/navigationCatalog.js'
import CatalogSettings from './CatalogSettings.vue'

export const catalogEditors = Object.values(NAVIGATION_CATALOG_DEFINITIONS).map(contract => Object.freeze({
  type: contract.editorKey, component: CatalogSettings,
  // The existing catalog panel is shared between the three record types.
  // Keep the instance stable when switching records, as in the old v-if branch.
  instanceKey: 'navigation-catalog-editor', settingsProp: false,
  getProps: ({ block }) => ({ block }),
}))
