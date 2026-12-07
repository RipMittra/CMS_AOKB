import { toEditorBlocks, writeDocument } from '../pageDocument.js'
import { validDirectoryLink } from './directoryLink.js'
function validate(record,kind) {
  if (!record || record.kind !== kind || !validDirectoryLink({directoryId:record.id,directoryRevision:record.draft_revision}) || typeof record.title !== 'string' || !record.title.trim() || record.title.length > 300) throw new Error('Некорректная запись справочника.')
}
function cloneContent(document,createId) {
  const fresh = row => ({...row,id:createId(),...(row.children ? {children:row.children.map(fresh)} : {})})
  return toEditorBlocks(document).map(fresh)
}
export function directoryRecord(record,createId = () => crypto.randomUUID()) {
  const center = record?.kind === 'center'
  validate(record,center ? 'center' : 'department')
  const block = {id:createId(),type:center ? 'catalogEntry' : 'catalogDetail',name:center ? 'Центр' : 'Отделение',
    settings:{title:record.title,directoryId:record.id,directoryRevision:record.draft_revision,unitSummary:record.summary || '',...(center ? {} : {unitHours:record.hours || ''})},
    children:cloneContent(record.content,createId)}
  if (!validDirectoryLink(block.settings)) throw new Error('Некорректные поля справочника.')
  if (center) {
    if (!Array.isArray(record.departments) || record.departments.length > 200) throw new Error('Некорректный список отделений.')
    const seen = new Set()
    for (const detail of record.departments) {
      if (detail.center_id !== record.id || seen.has(detail.id)) throw new Error('Некорректная связь отделения с центром.')
      seen.add(detail.id)
      block.children.push(directoryRecord(detail,createId))
    }
  }
  return block
}
export function directoryChanges(block) {
  if (!['catalogEntry','catalogDetail'].includes(block.type) || !block.settings?.directoryId || !validDirectoryLink(block.settings)) throw new Error('Запись не связана со справочником.')
  return localUnitChanges(block)
}
export function localUnitChanges(block) {
  if (!['catalogEntry','catalogDetail'].includes(block.type)) throw new Error('Выберите центр или отделение.')
  const changes = {title:block.settings.title,summary:block.settings.unitSummary || '',content:writeDocument((block.children ?? []).filter(child => child.type !== 'catalogDetail'))}
  if (block.type === 'catalogDetail') changes.hours = block.settings.unitHours || ''
  return changes
}
export function sameUnitContent(left,right) {
  const normalize = value => Array.isArray(value) ? value.map(normalize) : value && typeof value === 'object'
    ? Object.fromEntries(Object.keys(value).sort().filter(key => key !== 'id').map(key => [key,normalize(value[key])])) : value
  return JSON.stringify(normalize(left)) === JSON.stringify(normalize(right))
}
