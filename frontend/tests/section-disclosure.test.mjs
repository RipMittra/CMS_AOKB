import { test } from 'node:test'
import assert from 'node:assert/strict'
import { validSectionSettings } from '../app/shared/blocks/composite.js'
import { writeDocument, toEditorBlocks } from '../app/shared/pageDocument.js'

test('disclosure sections retain complete child content through persistence', () => {
  const section = { id:'structure', type:'section', settings:{ title:'Структура учреждения', collapsible:true }, children:[
    { id:'units', type:'list', settings:{ items:['Отделение 1','Отделение 2'] } },
  ] }
  const restored = toEditorBlocks(writeDocument([section]))[0]
  assert.equal(restored.settings.collapsible, true)
  assert.deepEqual(restored.children[0].settings.items, section.children[0].settings.items)
  assert.equal(restored.settings.title, section.settings.title)
})

test('disclosure mode requires a boolean and does not change legacy section defaults', () => {
  assert.equal(validSectionSettings({title:'Секция'}),true)
  for (const collapsible of [true,false]) assert.equal(validSectionSettings({collapsible}),true)
  for (const collapsible of ['false',1,null,{}]) assert.equal(validSectionSettings({collapsible}),false)
})
