import { getCoreBlockDefinition, createDefinedBlock } from './definitions.js'
import { LAYOUTS, createLayout } from './layouts.js'
import { hospital } from '../siteNavigation.js'
import { DEFAULT_MAP_EMBED_URL } from '../contactLinks.js'

/** Stable public block metadata, independent of Vue and the renderer. */
export function getCoreMetadata(type) {
  const definition = getCoreBlockDefinition(type)
  if (!definition) return null
  return {
    title: definition.title,
    category: definition.category,
    acceptsChildren: definition.acceptsChildren,
    fields: definition.fields,
    schemaVersion: 1,
  }
}

/** Keep existing defaults for already published block types. */
export function createCompatibleBlock(type, id, legacySettings, title) {
  if(type==='serviceCatalog')return {id,type,name:'Каталог услуг из справочника',settings:{title:'Найти услугу',source:'published_services',searchable:true,showCategories:true}}
  if (LAYOUTS[type] && type !== 'container') return createLayout(type,id)
  if (type === 'table') return { id,type,name:'Таблица',settings:{ rows:[['Заголовок 1','Заголовок 2'],['Значение','Значение']],header:true,caption:'' } }
  if (type === 'contactDirectory') return { id, type, name: title || 'Справочник контактов', settings: { title: '', entries: [], siteContacts: false, searchable:true } }
  if (type === 'contactMap') return {
    id, type, name: title || 'Карта проезда',
    settings: { title: 'Как добраться', address: hospital.address, mapUrl: DEFAULT_MAP_EMBED_URL, routeUrl: '' },
  }
  const definition = getCoreBlockDefinition(type)
  if (!definition) return {
    id, type, name: title || 'Новый блок', settings: legacySettings,
  }
  const block = createDefinedBlock(type, id)
  if (type !== 'container') {
    block.settings = { ...block.settings, ...legacySettings }
  }
  if (title) block.name = title
  return block
}
