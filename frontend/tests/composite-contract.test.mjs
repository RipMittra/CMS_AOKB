import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { COMPOSITE_BLOCK_DEFINITIONS } from '../app/shared/blocks/composite.js'
import { getBlockContract, createContractDefaults, createDefinedBlock, validateCoreBlock } from '../app/shared/blocks/definitions.js'
import { getAvailableBlocks, getBlockMetadata, getLeafMetadata } from '../app/shared/blocks/palette.js'
import { LAYOUTS, allowedChildren, createLayout } from '../app/shared/blocks/layouts.js'
import { createCompatibleBlock } from '../app/shared/blocks/catalog.js'
import { createBlockSettings } from '../app/stores/pageBuilderDefaults.js'
import { ALLOWED_TYPES, createCoreBlock, validateBlockTree, insertBlock, moveBlock } from '../app/shared/blocks/tree.js'
import { gridLayoutForDevice } from '../app/shared/blockStyles.js'
import { writeDocument, readDocument, toEditorBlocks } from '../app/shared/pageDocument.js'
const base=JSON.parse(readFileSync(new URL('./fixtures/layout-contract-baseline.json',import.meta.url),'utf8'))
test('all 35 palette entries, metadata, layout types and order remain stable',()=>{
 assert.deepEqual(getAvailableBlocks(true),base.palette)
 assert.deepEqual(LAYOUTS,base.layouts)
 assert.deepEqual(ALLOWED_TYPES,base.allowedTypes)
 for(const [type,children] of Object.entries(base.allowed))assert.deepEqual(allowedChildren(type),children)
})
for(const f of base.blocks){
 const {type}=f
 test(`${type}: contract and historical factories produce identical blocks`,()=>{
  const def=getBlockContract(type);assert.equal(def,COMPOSITE_BLOCK_DEFINITIONS[type]);assert.equal(def.acceptsChildren,true)
  assert.equal(def.rendererKey,type);assert.equal(def.editorKey,type);assert.equal(def.renderMode,type==='tabs'?'tabs':'grid')
  assert.deepEqual(getBlockMetadata(type),f.metadata);assert.equal(getLeafMetadata(type),null)
  assert.deepEqual(createContractDefaults(type),f.block.settings)
  assert.deepEqual(createBlockSettings(type),f.legacyDefaults)
  assert.deepEqual(createLayout(type,type),f.layout)
  assert.deepEqual(createCompatibleBlock(type,type,{title:'Custom'},'Custom'),f.custom)
  assert.deepEqual(createCompatibleBlock(type,type,createBlockSettings(type),f.metadata.title),f.block)
  assert.deepEqual(writeDocument([f.block]),f.document)
  const a=createLayout(type,'a'), b=createLayout(type,'b');a.settings.layout.gap=7;assert.equal(b.settings.layout.gap,24)
  a.children.push({id:'extra',type:'text',settings:{}});assert.equal(b.children.length,type==='textImage'?2:0)
  if(type==='textImage'){assert.equal(a.children[0].id,'a-text');assert.equal(b.children[0].id,'b-text');assert.notEqual(a.children[0].settings,b.children[0].settings)}
 })
 test(`${type}: historical validation, responsive layout and v1/v2 roundtrip`,()=>{
  for(const row of f.cases){
   const b={id:type,type,settings:row.settings,children:[]}
   assert.deepEqual(validateBlockTree([b]),row.tree)
   if(row.error)assert.throws(()=>writeDocument([b]),{message:row.error})
   else {assert.deepEqual(writeDocument([b]),row.doc);assert.deepEqual(writeDocument(toEditorBlocks(row.doc)),row.roundtrip);assert.deepEqual(readDocument({blocks:[b]}),row.legacy)}
   if(row.grid)assert.deepEqual(['base','desktop','tablet','mobile'].map(d=>gridLayoutForDevice(type,row.settings,d)),row.grid)
  }
 })
 test(`${type}: all permitted and prohibited direct child types match original policy`,()=>{
  assert.deepEqual(allowedChildren(type),f.allowed)
  for(const childType of ALLOWED_TYPES){
   const child=LAYOUTS[childType]?createLayout(childType,'child'):{id:'child',type:childType,settings:childType==='contactDirectory'?{entries:[]}:childType==='contactMap'?{title:'',address:'',mapUrl:'',routeUrl:''}:childType==='table'?{rows:[['']],header:true}:createBlockSettings(childType)}
   const result=validateBlockTree([{id:'root',type,settings:{},children:[child]}])
   assert.equal(result.errors.some(e=>e==='blocks[0].children[0]: type not allowed inside container'),!f.allowed.includes(childType),childType)
  }
 })
}
test('container historical core API and stricter core diagnostics remain unchanged',()=>{
 assert.deepEqual(createCoreBlock('container','c'),base.core)
 assert.deepEqual(createDefinedBlock('container','c'),base.defined)
 assert.deepEqual(base.blocks[0].cases.map(({settings})=>validateCoreBlock({type:'container',settings})),base.coreValidation)
})
test('move nested layout between containers preserves document and prevents self/descendant cycles',()=>{
 const s=createLayout('section','s'), c=createLayout('container','c'), tabs=createLayout('tabs','tabs')
 const tree=insertBlock([s,c,tabs],createLayout('textImage','pair'),'s');const moved=moveBlock(tree,'pair','c')
 assert.equal(tree[0].children[0].id,'pair');assert.equal(moved[0].children.length,0);assert.equal(moved[1].children[0].id,'pair')
 assert.throws(()=>moveBlock(tree,'s','pair'),/descendant/)
 assert.throws(()=>moveBlock(tree,'pair','tabs'),/not allowed/)
 assert.deepEqual(writeDocument(toEditorBlocks(writeDocument(moved))),writeDocument(moved))
})
