import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { NAVIGATION_CATALOG_DEFINITIONS, validCatalogSettings, isNavigationCatalogType } from '../app/shared/blocks/navigationCatalog.js'
import { getBlockContract, createContractDefaults } from '../app/shared/blocks/definitions.js'
import { getAvailableBlocks, getBlockMetadata, getLeafMetadata } from '../app/shared/blocks/palette.js'
import { LAYOUTS, allowedChildren, createLayout } from '../app/shared/blocks/layouts.js'
import { createCompatibleBlock } from '../app/shared/blocks/catalog.js'
import { createBlockSettings } from '../app/stores/pageBuilderDefaults.js'
import { ALLOWED_TYPES, validateBlockTree, insertBlock, moveBlock } from '../app/shared/blocks/tree.js'
import { validSectionFields } from '../app/shared/sectionFields.js'
import { writeDocument, readDocument, toEditorBlocks } from '../app/shared/pageDocument.js'
const base=JSON.parse(readFileSync(new URL('./fixtures/catalog-contract-baseline.json',import.meta.url),'utf8'))
const wrap=(kind,row)=>kind==='catalog'?[row]:[{...createLayout('catalog','root'),children:kind==='catalogEntry'?[row]:[{...createLayout('catalogEntry','entry'),children:[row]}]}]
function childBlock(child){return LAYOUTS[child]?createLayout(child,'child'):{id:'child',type:child,settings:child==='table'?{rows:[['']],header:true}:child==='contactMap'?{title:'',address:'',mapUrl:'',routeUrl:''}:child==='contactDirectory'?{entries:[]}:createBlockSettings(child)}}
test('all 35 palette types have a neutral contract, preserved ordering and stable keys',()=>{
 assert.equal(base.allowedTypes.length,35);assert.deepEqual(ALLOWED_TYPES,base.allowedTypes);assert.deepEqual(getAvailableBlocks(true),base.palette);assert.deepEqual(LAYOUTS,base.layouts)
 for(const row of base.palette){const c=getBlockContract(row.type);assert.ok(c,row.type);assert.equal(c.type,row.type);assert.equal(c.editorKey,row.type);assert.equal(c.rendererKey,row.type);assert.equal(typeof c.createDefaults,'function');assert.equal(typeof c.validateSettings,'function');assert.equal(c.acceptsChildren,Boolean(LAYOUTS[row.type]))}
 assert.equal(getBlockContract('unknown-block-type'),null)
})
for(const f of base.blocks){const {type}=f
 test(`${type}: contract, layout factory, direct settings and metadata preserve legacy data`,()=>{
  const c=getBlockContract(type);assert.equal(c,NAVIGATION_CATALOG_DEFINITIONS[type]);assert.equal(isNavigationCatalogType(type),true);assert.equal(c.acceptsChildren,true)
  assert.equal(c.renderMode,type==='catalog'?'catalog':'grid');assert.equal(c.requiresParent,type!=='catalog');assert.deepEqual(getBlockMetadata(type),f.metadata);assert.equal(getLeafMetadata(type),null)
  assert.deepEqual(createLayout(type,type),f.layout);assert.deepEqual(createContractDefaults(type),f.layout.settings);assert.deepEqual(createBlockSettings(type),f.legacyDefaults);assert.deepEqual(createCompatibleBlock(type,type,{title:'Custom'},'Custom'),f.custom)
  assert.deepEqual(writeDocument(wrap(type,createLayout(type,type))),f.doc);const a=createLayout(type,'a'),b=createLayout(type,'b');a.settings.title='Changed';a.children.push({id:'extra'});assert.deepEqual(b.settings,f.layout.settings);assert.deepEqual(b.children,[])
 })
 test(`${type}: catalog settings, link validation, error ordering and v1/v2 roundtrip`,()=>{
  const c=getBlockContract(type)
  for(const row of f.cases){const b={id:type,type,children:[]};if(Object.hasOwn(row,'settings'))b.settings=row.settings;const tree=wrap(type,b)
   assert.equal(validCatalogSettings(type,row.settings),row.catalog);assert.equal(c.treeValidation.validate(row.settings),row.catalog);assert.equal(validSectionFields(type,row.settings),row.section);assert.deepEqual(validateBlockTree(tree),row.tree)
   if(row.error)assert.throws(()=>writeDocument(tree),{message:row.error});else{assert.deepEqual(writeDocument(tree),row.doc);assert.deepEqual(writeDocument(toEditorBlocks(row.doc)),row.roundtrip);assert.deepEqual(readDocument({blocks:tree}),row.legacy)}
  }
 })
 test(`${type}: exact prior nesting behavior for all 35 block types`,()=>{
  assert.deepEqual(allowedChildren(type),f.allowed)
  for(const row of f.nesting){const b={...createLayout(type,type),children:[childBlock(row.child)]};assert.deepEqual(validateBlockTree(wrap(type,b)),row.tree,row.child)}
 })
}
test('linked records retain stable IDs, revisions and content when editing or moving within allowed parents',()=>{
 const catalog=createLayout('catalog','cat');const entry=createLayout('catalogEntry','entry');const detail=createLayout('catalogDetail','detail');const id='b95f78e8-fb47-4a56-bc72-4fdb2d45c511'
 detail.settings={title:'Отделение',directoryId:id,directoryRevision:3,directoryPublishedRevision:2,keepPageDescription:true,unitHours:'09:00'}
 let tree=insertBlock([catalog],entry,'cat');tree=insertBlock(tree,detail,'entry');tree=insertBlock(tree,{id:'h',type:'heading',settings:{text:'Описание',level:'h3'}},'detail');assert.ok(validateBlockTree(tree).valid)
 assert.deepEqual(writeDocument(toEditorBlocks(writeDocument(tree))),writeDocument(tree));assert.throws(()=>moveBlock(tree,'detail',null));assert.throws(()=>moveBlock(tree,'detail','cat'));assert.throws(()=>moveBlock(tree,'entry','detail'))
})
