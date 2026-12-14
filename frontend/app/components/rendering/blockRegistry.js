import { BLOCK_TYPES, getBlockContract } from '../../shared/blocks/definitions.js'
import { buildRegistry } from '../../shared/blocks/registry.js'
import { getCoreMetadata } from '../../shared/blocks/catalog.js'
import { getLeafMetadata } from '../../shared/blocks/palette.js'
export { getBlockMetadata, getAvailableBlocks } from '../../shared/blocks/palette.js'
import { tableRenderer } from '../Blocks/basic/table/renderer.js'
// Единая регистрация типов блоков. Идентификаторы должны оставаться стабильными:
// они уже используются в сохранённых страницах Django.
import { infoTilesRenderer } from '../Blocks/visual/info-tiles/renderer.js'
import { awardsRenderer } from '../Blocks/standalone/awards/renderer.js'
import { contactsRenderer } from '../Blocks/domain/contacts/renderer.js'
import { sliderRenderer } from '../Blocks/visual/slider/renderer.js'
import { departmentsRenderer } from '../Blocks/domain/departments/renderer.js'
import { employeesRenderer } from '../Blocks/employees/renderer.js'
import { headingRenderer } from '../Blocks/basic/heading/renderer.js'
import { heroRenderer } from '../Blocks/visual/hero/renderer.js'
import { demoBannerRenderer } from '../Blocks/visual/demo-banner/renderer.js'
import { documentsRenderer } from '../Blocks/documents/renderer.js'
import { imageRenderer } from '../Blocks/basic/image/renderer.js'
import { infpanelRenderer } from '../Blocks/standalone/infpanel/renderer.js'
import { listRenderer } from '../Blocks/basic/list/renderer.js'
import { newsRenderer } from '../Blocks/domain/news/renderer.js'
import { organizationsRenderer } from '../Blocks/standalone/organizations/renderer.js'
import { servicesRenderer } from '../Blocks/domain/services/renderer.js'
import { statisticRenderer } from '../Blocks/statistics/renderer.js'
import { textRenderer } from '../Blocks/basic/text/renderer.js'
import { buttonRenderer } from '../Blocks/basic/button/renderer.js'
import { dividerRenderer } from '../Blocks/basic/divider/renderer.js'
import { contactDirectoryRenderer } from '../Blocks/domain/contacts/renderer.js'
import { contactMapRenderer } from '../Blocks/domain/contacts/renderer.js'
import { serviceCatalogRenderer } from '../Blocks/domain/service-catalog/renderer.js'

const withSettings = (block) => ({ settings: block.settings ?? {} })

const rendererBindings = buildRegistry([
  serviceCatalogRenderer,
  demoBannerRenderer,
  documentsRenderer,
  contactDirectoryRenderer,
  contactMapRenderer,
  tableRenderer,
  buttonRenderer,
  dividerRenderer,
  heroRenderer,
  infoTilesRenderer,
  servicesRenderer,
  employeesRenderer,
  newsRenderer,
  departmentsRenderer,
  contactsRenderer,
  headingRenderer,
  textRenderer,
  imageRenderer,
  listRenderer,
  sliderRenderer,
  organizationsRenderer,
  infpanelRenderer,
  statisticRenderer,
  awardsRenderer,
], { label: 'leaf renderers', expectedKeys: BLOCK_TYPES.filter(type => !getBlockContract(type).acceptsChildren).map(type => getBlockContract(type).rendererKey) })

export const blockRegistry = Object.freeze(Object.fromEntries(Object.entries(rendererBindings).map(([type, binding]) => [type, {
  ...getLeafMetadata(type), component: binding.component,
  ...(binding.getProps ? { getProps: binding.getProps } : {}),
}])))

export function getBlockDefinition(type) {
  const legacy = typeof type === 'string' && Object.hasOwn(blockRegistry, type) ? blockRegistry[type] : null
  if (!legacy) return null
  const core = getCoreMetadata(type)
  return core ? { ...legacy, ...core } : legacy
}

export function getBlockProps(block) {
  const definition = getBlockDefinition(block.type)
  return definition?.getProps?.(block) ?? withSettings(block)
}
