import {test} from 'node:test'
import assert from 'node:assert/strict'
import {filterListItems,validListSettings} from '../app/shared/blocks/utility.js'
import {writeDocument,toEditorBlocks} from '../app/shared/pageDocument.js'

test('list search ignores case and ё without changing stored names or order',()=>{
  const items=['Приёмное отделение','Кардиология','Отделение реанимации']
  const before=structuredClone(items)
  assert.deepEqual(filterListItems(items,' ПРИЕМНОЕ '),['Приёмное отделение'])
  assert.deepEqual(filterListItems(items,'отделение'),[items[0],items[2]])
  assert.deepEqual(filterListItems(items,'нет совпадений'),[])
  assert.deepEqual(filterListItems(items,''),items)
  assert.deepEqual(items,before)
  const block={id:'units',type:'list',settings:{items,searchable:true}}
  assert.deepEqual(toEditorBlocks(writeDocument([block]))[0].settings.items,items)
})

test('search flag is optional, accepts booleans and rejects ambiguous values',()=>{
  assert.ok(validListSettings({items:[]}))
  for(const searchable of [true,false])assert.ok(validListSettings({searchable}))
  for(const searchable of ['false',1,null,{}])assert.equal(validListSettings({searchable}),false)
})
