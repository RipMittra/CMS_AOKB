import { MAX_BLOCK_DEPTH, validateBlockTree } from './blocks/tree.js'
export const DOCUMENT_VERSION = 2
export const STYLE_KEYS = ['width','minWidth','maxWidth','height','minHeight','maxHeight','padding','paddingTop','paddingRight','paddingBottom','paddingLeft','marginTop','marginRight','marginBottom','marginLeft','fontSize','textColor','backgroundColor','borderColor','borderWidth','borderStyle','borderRadius','shadow','align','layout','columns','gap']
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value)
const copy = value => JSON.parse(JSON.stringify(value))
function checkStyle(s) {
 if (!object(s)) throw new Error('Оформление должно быть объектом')
 for (const [key,value] of Object.entries(s)) {
  if (!STYLE_KEYS.includes(key)) throw new Error(`Неизвестный параметр оформления: ${key}`)
  if (['width','minWidth','maxWidth','height','minHeight','maxHeight'].includes(key)) {
   if (!(typeof value === 'number' && Number.isFinite(value) && value >= 0) && !(typeof value === 'string' && /^(auto|\d+(?:\.\d+)?(?:px|%|rem|vh|vw))$/.test(value))) throw new Error(`Некорректный размер: ${key}`)
  } else if (key.endsWith('Color')) {
   if (typeof value !== 'string' || !/^#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i.test(value)) throw new Error(`Некорректный цвет: ${key}`)
  } else if (key === 'layout') {
   if (!object(value)) throw new Error('Некорректный layout')
   for (const [field,n] of Object.entries(value)) {
    if (field === 'mode' && ['grid','flex'].includes(n)) continue
    if (!['columns','gap'].includes(field) || typeof n !== 'number' || !Number.isFinite(n) || n < 0 || (field === 'columns' && (!Number.isInteger(n) || n < 1 || n > 4))) throw new Error('Некорректные параметры layout')
   }
  } else if (['align','shadow','borderStyle'].includes(key)) {
   const allowed = { align:['left','center','right','justify'],shadow:['none','soft','strong'],borderStyle:['none','solid','dashed','dotted'] }
   if (!allowed[key].includes(value)) throw new Error(`Некорректное значение: ${key}`)
  } else if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) throw new Error(`Некорректное число: ${key}`)
 }
}
function checkResponsive(value = {}) {
 if (!object(value)) throw new Error('Адаптивные настройки должны быть объектом')
 for (const [device,style] of Object.entries(value)) {
  if (!['desktop','tablet','mobile'].includes(device)) throw new Error('Неизвестное устройство')
  checkStyle(style)
 }
}
function toV2(block) {
 const { responsive = {}, ...settings } = block.settings ?? {}
 const data = {}, style = {}
 for (const [key,value] of Object.entries(settings)) (STYLE_KEYS.includes(key) ? style : data)[key] = value
 if (style.layout === 'grid' || style.layout === 'flex') style.layout = {mode:style.layout}
 for (const flag of ['hidden','locked']) if (block[flag] !== undefined && typeof block[flag] !== 'boolean') throw new Error('Некорректный флаг блока')
 checkStyle(style);checkResponsive(responsive)
 return { id:block.id,type:block.type,name:Object.hasOwn(block,'name') ? block.name : block.type,data,style,responsive,
  ...(block.hidden !== undefined ? {hidden:block.hidden} : {}),...(block.locked !== undefined ? {locked:block.locked} : {}),
  ...(block.children ? {children:block.children.map(toV2)} : {}) }
}
function toLegacy(block) {
 if (!object(block) || !object(block.data) || !object(block.style)) throw new Error('Некорректный блок v2')
 checkStyle(block.style);checkResponsive(block.responsive)
 if (Object.keys(block.data).some(key => STYLE_KEYS.includes(key) || key === 'responsive')) throw new Error('Оформление не должно храниться в data')
 return { id:block.id,type:block.type,name:Object.hasOwn(block,'name') ? block.name : block.type,settings:{...block.data,...block.style,responsive:block.responsive ?? {}},
  ...(block.hidden !== undefined ? {hidden:block.hidden} : {}),...(block.locked !== undefined ? {locked:block.locked} : {}),
  ...(block.children ? {children:block.children.map(toLegacy)} : {}) }
}
export function readDocument(input) {
 if (!object(input) || !Array.isArray(input.blocks)) throw new Error('Ожидается документ с массивом blocks')
 const version = Object.hasOwn(input, 'schemaVersion') ? input.schemaVersion : 1
 if (![1,2].includes(version)) throw new Error('Неподдерживаемая версия документа')
 // Check depth/IDs before recursively migrating potentially untrusted trees.
 if (version === 1) {
  const result=validateBlockTree(input.blocks)
  if (!result.valid) throw new Error(result.errors.join('; '))
 }
 let blocks
 if (version === 2) {
  function convert(nodes,depth=0) {
   if (!Array.isArray(nodes) || (depth>MAX_BLOCK_DEPTH && nodes.length)) throw new Error('Недопустимая вложенность')
   return nodes.map(b => { const result=toLegacy({...b,children:undefined}); if(b.children !== undefined)result.children=convert(b.children,depth+1);return result })
  }
  blocks=convert(input.blocks)
 } else blocks=input.blocks
 const validation=validateBlockTree(blocks)
 if (!validation.valid) throw new Error(validation.errors.join('; '))
 const migrated=blocks.map(toV2)
 return {schemaVersion:DOCUMENT_VERSION,blocks:copy(migrated)}
}
export function toEditorBlocks(document) { return readDocument(document).blocks.map(toLegacy) }
export function writeDocument(blocks) { return readDocument({schemaVersion:1,blocks}) }
