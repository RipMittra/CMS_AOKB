import { BLOCK_TYPES, getBlockContract } from '../../../shared/blocks/definitions.js'
import { buildRegistry } from '../../../shared/blocks/registry.js'
import { catalogEditors } from '../../Blocks/catalog/editor.js'
import { compositeEditors } from '../../Blocks/composite/editor.js'
import { documentsEditor } from '../../Blocks/documents/editor.js'
import { headingEditor } from '../../Blocks/basic/heading/editor.js'
import { textEditor } from '../../Blocks/basic/text/editor.js'
import { imageEditor } from '../../Blocks/basic/image/editor.js'

import { listEditor } from '../../Blocks/basic/list/editor.js'
import { buttonEditor } from '../../Blocks/basic/button/editor.js'
import { dividerEditor } from '../../Blocks/basic/divider/editor.js'
import { tableEditor } from '../../Blocks/basic/table/editor.js'

import { heroEditor } from '../../Blocks/visual/hero/editor.js'
import { demoBannerEditor } from '../../Blocks/visual/demo-banner/editor.js'
import { sliderEditor } from '../../Blocks/visual/slider/editor.js'
import { infoTilesEditor } from '../../Blocks/visual/info-tiles/editor.js'

import { servicesEditor } from '../../Blocks/domain/services/editor.js'
import { newsEditor } from '../../Blocks/domain/news/editor.js'
import { departmentsEditor } from '../../Blocks/domain/departments/editor.js'
import { contactsEditor } from '../../Blocks/domain/contacts/editor.js'
import { employeesEditor } from '../../Blocks/employees/editor.js'
import { serviceCatalogEditor } from '../../Blocks/domain/service-catalog/editor.js'
import { contactDirectoryEditor } from '../../Blocks/domain/contacts/editor.js'
import { contactMapEditor } from '../../Blocks/domain/contacts/editor.js'

import { organizationsEditor } from '../../Blocks/standalone/organizations/editor.js'
import { infpanelEditor } from '../../Blocks/standalone/infpanel/editor.js'
import { statisticEditor } from '../../Blocks/statistics/editor.js'
import { awardsEditor } from '../../Blocks/standalone/awards/editor.js'

const editors = buildRegistry([documentsEditor, headingEditor, textEditor, imageEditor, listEditor, buttonEditor, dividerEditor, tableEditor, heroEditor, demoBannerEditor, sliderEditor, infoTilesEditor, servicesEditor, newsEditor, departmentsEditor, contactsEditor, employeesEditor, serviceCatalogEditor, contactDirectoryEditor, contactMapEditor, organizationsEditor, infpanelEditor, statisticEditor, awardsEditor, ...compositeEditors, ...catalogEditors], { label: 'block editors', expectedKeys: BLOCK_TYPES.map(type => getBlockContract(type).editorKey) })

export function getBlockEditor(type) {
  return typeof type === 'string' && Object.hasOwn(editors, type) ? editors[type] : null
}
