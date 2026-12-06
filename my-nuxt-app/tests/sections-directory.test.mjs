import {test} from 'node:test'
import assert from 'node:assert/strict'
import {filterTiles,tileCategories,safeTileUrl} from '../app/shared/blocks/infoTiles.js'
import {contactAnchor,identifyContacts,filterContacts,publishedContactSource} from '../app/shared/contactDirectory.js'
import {writeDocument,toEditorBlocks} from '../app/shared/pageDocument.js'

test('catalog filters preserve manual order and saved data, including historical tiles',()=>{
  const items=[{title:'Бета',description:'Работа',category:'Группа'}, {title:'Альфа',description:'ПРИЁМ',category:'Группа'}, {title:'Старый'}]
  const before=JSON.stringify(items)
  assert.deepEqual(tileCategories(items),['Группа'])
  assert.deepEqual(filterTiles(items,'приём','Группа'),[items[1]])
  assert.deepEqual(filterTiles(items,'','Группа'),items.slice(0,2))
  assert.equal(filterTiles(items,'нет').length,0)
  assert.equal(JSON.stringify(items),before)
})
test('tile URLs prevent active unsafe links and preserve nested paths and contact anchors',()=>{
  for(const value of ['javascript:alert(1)','//evil.test','/\\evil.test','https://a.test\nx','https://u:p@a.test','data:text/html,x'])assert.equal(safeTileUrl(value),'')
  assert.equal(safeTileUrl('/departments/unit/#contact-x',true),'/departments/unit/#contact-x')
  assert.equal(safeTileUrl('https://example.org/doc.pdf'),'https://example.org/doc.pdf')
  assert.equal(safeTileUrl('https://example.org',true),'')
})
test('contacts get IDs on explicit editing only, preserving existing identities',()=>{
  const old=[{name:'Old'},{id:'known',name:'Known'}]
  let n=0
  const next=identifyContacts(old,()=>`entry-${++n}`)
  assert.equal(old[0].id,undefined)
  assert.deepEqual(next.map(x=>x.id),['entry-1','known'])
  assert.deepEqual(identifyContacts(next,()=>assert.fail('must retain ID')),next)
  assert.equal(contactAnchor('block',next[0].id),contactAnchor('block',{...next[0],name:'Renamed'}.id))
  assert.notEqual(contactAnchor('block',next[0].id),contactAnchor('other',next[0].id))
  assert.equal(contactAnchor('block',undefined),undefined)
  assert.equal(filterContacts([{group:'Группа',email:'office@example.org'}],'OFFICE').length,1)
})
test('global contacts require exactly one visible marked root in the published snapshot',()=>{
  const dir={type:'contactDirectory',settings:{siteContacts:true,entries:[]}}
  assert.equal(publishedContactSource([dir]),dir.settings)
  assert.equal(publishedContactSource([dir,{...dir}]),null)
  assert.equal(publishedContactSource([{...dir,hidden:true}]),null)
  assert.equal(publishedContactSource([{type:'section',children:[dir]}]),null)
  assert.equal(publishedContactSource(null),null)
})
test('new fields roundtrip and invalid IDs, groups and flags are rejected',()=>{
  const entries=[{id:'stable',name:'Name',address:'',hours:'',phone:'',email:'',group:'Group'}]
  const block={id:'directory',type:'contactDirectory',settings:{entries,searchable:true}}
  const doc=writeDocument([block]);assert.deepEqual(writeDocument(toEditorBlocks(doc)),doc)
  for(const patch of [{id:'bad id'},{id:''},{id:22},{group:22},{email:22}])assert.throws(()=>writeDocument([{...block,settings:{entries:[{...entries[0],...patch}]}}]))
  assert.throws(()=>writeDocument([{...block,settings:{entries:[entries[0],entries[0]]}}]))
  for(const settings of [{searchable:'yes'},{filterable:1},{items:[{category:1}]},{items:[{actionUrl:1}]}])assert.throws(()=>writeDocument([{id:'tiles',type:'infoTiles',settings}]))
})
