// Optional additions to historical documents; no IDs are generated while reading.
import { validDocumentsSettings } from './blocks/documents.js'
export function validSectionFields(type, settings = {}) {
  if(!settings || typeof settings!=='object' || Array.isArray(settings))return false
  if (type === 'documents') return validDocumentsSettings(settings)
  const string = (row,key,max) => !(key in row) || (typeof row[key]==='string' && row[key].length<=max)
  if(type==='serviceCatalog')return string(settings,'title',300) && (!('source' in settings)||settings.source==='published_services') && ['searchable','showCategories'].every(key=>!(key in settings)||typeof settings[key]==='boolean')
  if(type==='heading') {
    return string(settings,'text',1000)
      && (!('level' in settings) || ['h1','h2','h3','h4','h5','h6'].includes(settings.level))
  }
  if(type==='employees') {
    const items='items' in settings ? settings.items : []
    if(!Array.isArray(items) || items.length>1000)return false
    const limits={id:100,name:300,position:500,department:500,experience:100,description:10000,imageUrl:2048,linkUrl:2048}
    return items.every(row=>row && typeof row==='object' && !Array.isArray(row) && Object.entries(limits).every(([key,max])=>string(row,key,max)))
  }
  if(type==='infoTiles') {
    if(['searchable','filterable'].some(key=>key in settings && typeof settings[key]!=='boolean'))return false
    if('items' in settings && (!Array.isArray(settings.items) || settings.items.length>1000))return false
    return (settings.items ?? []).every(row=>row && typeof row==='object' && !Array.isArray(row) &&
      string(row,'category',200) && string(row,'actionUrl',2048))
  }
  if(type==='contactDirectory') {
    if(!Array.isArray(settings.entries))return false
    if('searchable' in settings && typeof settings.searchable!=='boolean')return false
    const ids=new Set()
    return (settings.entries ?? []).every(row=>{
      if(!row || typeof row!=='object' || Array.isArray(row) || !string(row,'email',254) || !string(row,'group',200))return false
      if(!string(row,'purpose',500) || ('inFooter' in row && typeof row.inFooter!=='boolean'))return false
      if(!string(row,'linkText',200) || !string(row,'linkUrl',2048) || ('showLink' in row && typeof row.showLink!=='boolean'))return false
      if('methods' in row && (!Array.isArray(row.methods) || row.methods.length>20 || row.methods.some(method=>
        !method || typeof method!=='object' || Array.isArray(method) || !['phone','email'].includes(method.kind)
        || typeof method.value!=='string' || method.value.length>(method.kind==='email'?254:500)
        || typeof method.label!=='string' || method.label.length>200)))return false
      if('id' in row) {
        if(typeof row.id!=='string' || !/^[A-Za-z0-9_-]{1,100}$/.test(row.id) || ids.has(row.id))return false
        ids.add(row.id)
      }
      return true
    })
  }
  return true
}
