import { boundedString, optionalBoundedString } from './validation.js'
import { validBasicSettings } from './basic.js'
import { hospital } from '../siteNavigation.js'
import { DEFAULT_MAP_EMBED_URL } from '../contactLinks.js'

const string = optionalBoundedString
export function validServiceCatalogSettings(settings) {
  if (!validBasicSettings(settings)) return false
  if (!string(settings,'catalogTitle',300)) return false
  if ('catalogSelection' in settings && !['all','selected'].includes(settings.catalogSelection)) return false
  if (!['catalogGroups','catalogCategories'].every(k => !(k in settings) || (Array.isArray(settings[k]) && settings[k].length <= 300 && settings[k].every(id => Number.isSafeInteger(id) && id > 0)))) return false
  return string(settings,'title',300) && (!('source' in settings)||['published_services','published_service_list'].includes(settings.source)) && ['searchable','showCategories','showHowTo'].every(key=>!(key in settings)||typeof settings[key]==='boolean')
}

export function validEmployeesSettings(settings) {
  if (!validBasicSettings(settings)) return false
    if(!['cards','profile','directory','selected'].includes(Object.hasOwn(settings, 'displayMode') ? settings.displayMode : 'cards'))return false
    const items='items' in settings ? settings.items : []
    if(!Array.isArray(items) || items.length>1000)return false
    if(settings.displayMode==='profile' && items.length!==1)return false
    const limits={id:100,name:300,position:500,department:500,experience:100,description:10000,imageUrl:2048,linkUrl:2048,biographyHtml:100000,sourceUrl:2048,phone:100,phoneLabel:200,education:30000,accreditation:30000,qualification:30000}
    return items.every(row=>row && typeof row==='object' && !Array.isArray(row) && Object.entries(limits).every(([key,max])=>string(row,key,max)))

}

export function validContactDirectorySettings(settings) {
  if (!validBasicSettings(settings)) return false
    if ('contactLayout' in settings && !['auto', 'tiles', 'list'].includes(settings.contactLayout)) return false
    if (!['local', 'selected'].includes(Object.hasOwn(settings, 'contactMode') ? settings.contactMode : 'local')) return false
    const selected = Object.hasOwn(settings, 'selectedContactIds') ? settings.selectedContactIds : []
    if (!Array.isArray(selected) || selected.length > 100 || selected.some(id => !boundedString(id, 200) || !id) || new Set(selected).size !== selected.length) return false
    if ('sourceBlockId' in settings && (!boundedString(settings.sourceBlockId, 200) || !settings.sourceBlockId)) return false
    if(!Array.isArray(settings.entries))return false
    if('searchable' in settings && typeof settings.searchable!=='boolean')return false
    const ids=new Set()
    return (settings.entries ?? []).every(row=>{
      if(!row || typeof row!=='object' || Array.isArray(row) || !string(row,'email',254) || !string(row,'group',200))return false
      if(!string(row,'purpose',500) || ('inFooter' in row && typeof row.inFooter!=='boolean'))return false
      if(!string(row,'linkText',200) || !string(row,'linkUrl',2048) || ('showLink' in row && typeof row.showLink!=='boolean'))return false
      if('methods' in row && (!Array.isArray(row.methods) || row.methods.length>20 || row.methods.some(method=>
        !method || typeof method!=='object' || Array.isArray(method) || !['phone','email'].includes(method.kind)
        || !boundedString(method.value, method.kind==='email'?254:500)
        || !boundedString(method.label, 200))))return false
      if('id' in row) {
        if(typeof row.id!=='string' || !/^[A-Za-z0-9_-]{1,100}$/.test(row.id) || ids.has(row.id))return false
        ids.add(row.id)
      }
      return true
    })

}

export function validContactDirectoryEntries(settings) {
  const entries = settings?.entries
  return Array.isArray(entries) && entries.length <= 100 && entries.every(entry =>
    validBasicSettings(entry) && ['name', 'address', 'hours', 'phone'].every(key =>
      boundedString(entry[key], 500)) && (!('inHeader' in entry) || typeof entry.inHeader === 'boolean'))
}

export function validSiteContactsFlag(settings) {
  return !validBasicSettings(settings) || !('siteContacts' in settings) || typeof settings.siteContacts === 'boolean'
}

export function validContactMapSettings(settings) {
  return ['title', 'address', 'mapUrl', 'routeUrl'].every(key => boundedString(settings?.[key], 2048))
    && ['buttonText', 'corpusLabel', 'corpusAddress', 'hospitalLabel', 'hospitalAddress'].every(key => optionalBoundedString(settings, key, 2048))
}

const define = (type, title, description, createDefaults, extra = {}) => Object.freeze({
  type, title, description, category: 'content', acceptsChildren: false,
  createDefaults, validateSettings: validBasicSettings, rendererKey: type, editorKey: type, ...extra,
})
const simpleDefaults = (title) => () => ({ title, description: '' })
const serviceCatalogDefaults = () => ({title:'Найти услугу',source:'published_service_list',searchable:true,showCategories:true})
const contactDirectoryDefaults = () => ({title:'',entries:[],siteContacts:false,searchable:true})
const contactMapDefaults = () => ({title:'Как добраться',buttonText:'Найти адрес на карте',address:hospital.address,mapUrl:DEFAULT_MAP_EMBED_URL,routeUrl:''})
export const DOMAIN_BLOCK_DEFINITIONS = Object.freeze({
  services: define('services', 'Полезные разделы', 'Карточки с быстрыми ссылками', simpleDefaults('Полезные разделы')),
  news: define('news', 'Новости', 'Блок новостей и объявлений', simpleDefaults('Новости')),
  departments: define('departments', 'Отделения', 'Блок медицинских подразделений', simpleDefaults('Отделения')),
  contacts: define('contacts', 'Контакты', 'Адрес и контактная информация', simpleDefaults('Контактная информация')),
  employees: define('employees', 'Сотрудники', 'Карточки врачей и медицинских специалистов', () => ({ title:'Сотрудники', description:'', items:[] }), { validateSettings: validEmployeesSettings }),
  serviceCatalog: define('serviceCatalog', 'Каталог услуг из справочника', 'Поиск и направления опубликованных услуг', serviceCatalogDefaults, { validateSettings: validServiceCatalogSettings, createLegacyDefaults: simpleDefaults('Новый блок'), createCompatibleSettings: serviceCatalogDefaults }),
  contactDirectory: define('contactDirectory', 'Справочник контактов', 'Адреса, графики и телефоны', contactDirectoryDefaults, { validateSettings: validContactDirectorySettings, treeValidation: Object.freeze([
    Object.freeze({ validate: validContactDirectoryEntries, message: 'invalid contact directory' }),
    Object.freeze({ validate: validSiteContactsFlag, message: 'invalid site contacts flag' }),
  ]), createLegacyDefaults: simpleDefaults('Новый блок'), createCompatibleSettings: contactDirectoryDefaults, compatibleName: title => title || 'Справочник контактов' }),
  contactMap: define('contactMap', 'Карта проезда', 'Встраиваемая карта и ссылка на маршрут', contactMapDefaults, { treeValidation: Object.freeze({ validate: validContactMapSettings, message: 'invalid contact map settings' }), createLegacyDefaults: simpleDefaults('Новый блок'), createCompatibleSettings: contactMapDefaults, compatibleName: title => title || 'Карта проезда' }),
})

