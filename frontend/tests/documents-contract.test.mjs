import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { getBlockContract, createContractDefaults } from '../app/shared/blocks/definitions.js'
import { createBlockSettings } from '../app/stores/pageBuilderDefaults.js'
import { createCompatibleBlock } from '../app/shared/blocks/catalog.js'
import { getAvailableBlocks } from '../app/shared/blocks/palette.js'
import { visibleDocuments } from '../app/shared/blocks/documents.js'
import { validateBlockTree, ALLOWED_TYPES, insertBlock } from '../app/shared/blocks/tree.js'
import { validSectionFields } from '../app/shared/sectionFields.js'
import { allowedChildren } from '../app/shared/blocks/layouts.js'
import { readDocument, writeDocument, toEditorBlocks } from '../app/shared/pageDocument.js'
const block = (settings) => ({ id:'docs', type:'documents', name:'Документы', settings })
const fixture = name => JSON.parse(readFileSync(new URL(`./fixtures/${name}`, import.meta.url), 'utf8'))

test('pilot contract preserves legacy factory defaults, identity and independent settings', () => {
  const def = getBlockContract('documents')
  assert.equal(def.type, 'documents')
  assert.equal(def.rendererKey, def.type)
  assert.equal(def.editorKey, def.type)
  assert.equal(def.acceptsChildren, false)
  assert.deepEqual(createContractDefaults('documents'), {title:'Новый блок',description:''})
  const a = createCompatibleBlock('documents','a',createBlockSettings('documents'),'Документы')
  const b = createCompatibleBlock('documents','b',createBlockSettings('documents'),'Документы')
  assert.deepEqual(a,{id:'a',type:'documents',name:'Документы',settings:{title:'Новый блок',description:''}})
  a.settings.title = 'Изменено'
  assert.equal(b.settings.title,'Новый блок')
  assert.equal(createContractDefaults('unknown-block-type'),null)
})

test('neutral palette preserves all original entries, order and descriptions', () => {
  const old = fixture('block-palette-baseline.json')
  assert.deepEqual(getAvailableBlocks(), old.root)
  assert.deepEqual(getAvailableBlocks(true), old.all)
  assert.deepEqual([...new Set(old.all.map(x=>x.type))].sort(), [...new Set(ALLOWED_TYPES)].sort())
})

test('existing documents round-trip through v1 and v2 without adding item identifiers or defaults', () => {
  const original = block({title:'Документы', items:[{title:'Памятка',url:'/media/a.pdf'},{title:'Внешний PDF',url:'https://example.org/b.pdf?view=1'}], padding:12})
  const v2 = writeDocument([original])
  assert.equal(v2.schemaVersion,2)
  assert.deepEqual(v2.blocks[0].data,{title:original.settings.title,items:original.settings.items})
  assert.deepEqual(v2.blocks[0].style,{padding:12})
  assert.deepEqual(readDocument(v2),v2)
  assert.deepEqual(writeDocument(toEditorBlocks(v2)),v2)
  assert.deepEqual(readDocument({blocks:[block({})]}).blocks[0].data,{})
})

test('documents validation agrees with all original server fixture outcomes', () => {
  for(const entry of fixture('documents-validation.json')) {
    const intentionalChange=['existing divergence: null items','existing divergence: extra item field'].includes(entry.name)
    assert.equal(entry.frontend !== entry.backend,intentionalChange,entry.name)
    assert.equal(validSectionFields('documents',entry.settings),entry.backend,entry.name)
    assert.equal(validateBlockTree([block(entry.settings)]).valid,entry.backend,entry.name)
  }
})

test('existing placement policy for documents is preserved', () => {
  for(const type of ['catalogEntry','catalogDetail','container','section','columns2','columns3']) assert.ok(allowedChildren(type).includes('documents'),type)
  for(const type of ['catalog','card','tabs','textImage']) assert.ok(!allowedChildren(type).includes('documents'),type)
  const catalog = [{id:'cat',type:'catalog',settings:{},children:[{id:'entry',type:'catalogEntry',settings:{},children:[]}]}]
  assert.equal(validateBlockTree(insertBlock(catalog,block({}),'entry')).valid,true)
  assert.throws(()=>insertBlock(catalog,block({}),'cat'))
  assert.equal(validateBlockTree([{...block({}),children:[{id:'child',type:'text',settings:{}}]}]).valid,false)
})

test('public document projection keeps PDF and download behaviour and rejects unsafe URLs', () => {
  assert.deepEqual(visibleDocuments({items:[
    {title:'Local',url:'/media/a.PDF#page=1'},
    {title:'External',url:'https://example.org/a.pdf?x=1'},
    {title:'Other',url:'/help'},
    {title:'Unsafe',url:'javascript:alert(1)'},
    {title:'Protocol relative',url:'//example.org/file.pdf'},
    {title:'Credentials',url:'https://user:pass@example.org/file.pdf'},
    {title:'',url:'/media/no-title.pdf'}, null,
  ]}),[
    {title:'Local',url:'/media/a.PDF#page=1',format:'PDF',canDownload:true},
    {title:'External',url:'https://example.org/a.pdf?x=1',format:'PDF',canDownload:false},
    {title:'Other',url:'/help',format:'Документ',canDownload:false},
  ])
  assert.deepEqual(visibleDocuments({}),[])
})
