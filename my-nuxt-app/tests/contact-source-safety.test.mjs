import test from 'node:test'
import assert from 'node:assert/strict'
import { contactSourcePlacement, siteContactPresentation } from '../app/shared/contactDirectory.js'

const directory = (id, extra = {}) => ({
  id, type:'contactDirectory', settings:{siteContacts:true, address:'Проверочный адрес',
    entries:[{name:'Регистратура',phone:'8 (4162) 12-34-56',inHeader:true}]}, ...extra,
})

test('hidden and nested sources cannot supply global contacts or be newly assigned', () => {
  const blocks = [
    directory('hidden',{hidden:true}),
    {id:'tabs',type:'tabs',children:[directory('nested')]},
    {id:'container',type:'container',hidden:true,children:[directory('hidden-child')]},
  ]
  const result = siteContactPresentation(blocks)
  assert.equal(result.available,false)
  assert.deepEqual(result.contacts,[])
  assert.equal(result.address,'Адрес временно недоступен')
  for (const id of ['hidden','nested','hidden-child','missing','tabs']) {
    assert.equal(contactSourcePlacement(blocks,id).canAssign,false)
  }
  assert.equal(contactSourcePlacement(blocks,'hidden-child').hidden,true)
})

test('ambiguous sources fail closed without choosing or modifying a directory', () => {
  const blocks = [directory('first'),directory('second')]
  const before = structuredClone(blocks)
  assert.equal(siteContactPresentation(blocks).available,false)
  assert.deepEqual(siteContactPresentation(blocks).contacts,[])
  assert.equal(contactSourcePlacement(blocks,'first').sourceCount,2)
  assert.equal(contactSourcePlacement(blocks,'first').canAssign,false)
  assert.deepEqual(blocks,before)
})

test('untrusted phone values never reach the header or footer as links', () => {
  const block = directory('main')
  block.settings.entries = [
    {name:'Регистратура',phone:'8 (4162) 12-34-56',inHeader:true},
    {name:'Приёмная',phone:'+7 4162 65-43-21',inHeader:false},
    ...['javascript:alert(1)','+74162123456?x=1','+74162123456\r\nInjected:value','<img src=x onerror=alert(1)>'].map(phone=>({name:'Недоверенная запись',phone,inHeader:true})),
    {name:'',phone:'+74162123456',inHeader:true},
    {name:'Почта',email:'mail@example.org',inHeader:true},
  ]
  const result = siteContactPresentation([block])
  assert.deepEqual(result.contacts.map(row=>row.phoneLink),['+74162123456','+74162654321'])
  assert.deepEqual(result.header.map(row=>row.label),['Регистратура'])
  assert.ok(result.contacts.every(row=>/^\+7\d{10}$/.test(row.phoneLink)))
})

test('assignment does not silently replace another source or mutate content', () => {
  const main = directory('main')
  const other = directory('other',{settings:{siteContacts:false,entries:[]}})
  const blocks = [main,other]
  const before = structuredClone(blocks)
  assert.equal(contactSourcePlacement(blocks,'main').canAssign,true)
  assert.equal(contactSourcePlacement(blocks,'other').canAssign,false)
  siteContactPresentation(blocks)
  assert.deepEqual(blocks,before)
})
