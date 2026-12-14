import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { getBlockContract, createContractDefaults, createDefinedBlock, getCoreBlockDefinition } from '../app/shared/blocks/definitions.js'
import { createBlockSettings, normalizePagesHero } from '../app/stores/pageBuilderDefaults.js'
import { createCompatibleBlock } from '../app/shared/blocks/catalog.js'
import { createCoreBlock, validateBlockTree, insertBlock } from '../app/shared/blocks/tree.js'
import { validSectionFields } from '../app/shared/sectionFields.js'
import { getAvailableBlocks } from '../app/shared/blocks/palette.js'
import { readDocument, writeDocument, toEditorBlocks } from '../app/shared/pageDocument.js'
const baseline = JSON.parse(readFileSync(new URL('./fixtures/visual-contract-baseline.json', import.meta.url), 'utf8'))
// Only the ID source is replaced, scoped to each synchronous assertion.
function withFixtureIds(fn) {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'crypto')
  let id = 0
  Object.defineProperty(globalThis,'crypto',{value:{randomUUID:()=>`fixture-${++id}`},configurable:true})
  try { return fn() } finally { if (descriptor) Object.defineProperty(globalThis,'crypto',descriptor); else delete globalThis.crypto }
}
test('visual contracts preserve all 35 palette entries and their order', () => assert.deepEqual(getAvailableBlocks(true), baseline.palette))
for (const fixture of baseline.blocks) {
  const {type,settings} = fixture
  test(`${type}: contract, production defaults, old factory APIs and JSON shape`, () => {
    const contract=getBlockContract(type)
    assert.equal(contract.type,type); assert.equal(contract.rendererKey,type); assert.equal(contract.editorKey,type); assert.equal(contract.acceptsChildren,false)
    assert.deepEqual(withFixtureIds(()=>createContractDefaults(type)),settings)
    assert.deepEqual(withFixtureIds(()=>createBlockSettings(type)),settings)
    assert.deepEqual(createCompatibleBlock(type,type,{},'Пользовательское имя'),fixture.partial)
    assert.deepEqual(withFixtureIds(()=>createCompatibleBlock(type,type,createBlockSettings(type),contract.title)),fixture.block)
    assert.deepEqual(writeDocument([fixture.block]),fixture.document)
    if(type==='infoTiles') { assert.deepEqual(createCoreBlock(type,type),fixture.core); assert.deepEqual(createDefinedBlock(type,type),fixture.defined) }
    else assert.equal(getCoreBlockDefinition(type),null)
  })
  test(`${type}: historical document acceptance, normalization and roundtrip`, () => {
    for (const row of fixture.cases) {
      const b={id:type,type,settings:row.settings}
      assert.equal(validSectionFields(type,row.settings),row.fields)
      assert.deepEqual(validateBlockTree([b]),row.tree)
      if(row.error) assert.throws(()=>writeDocument([b]),{message:row.error})
      else { assert.deepEqual(writeDocument([b]),row.serialized); assert.deepEqual(writeDocument(toEditorBlocks(row.serialized)),row.roundtrip); assert.deepEqual(readDocument({blocks:[b]}),row.legacy) }
      if(type==='hero') assert.deepEqual(withFixtureIds(()=>normalizePagesHero([{id:'p',blocks:[b]}])),row.normalized)
    }
  })
  test(`${type}: insertion inside catalog, leaf nesting policy and independent defaults`, () => {
    const cat=[{id:'cat',type:'catalog',settings:{},children:[{id:'entry',type:'catalogEntry',settings:{},children:[{id:'detail',type:'catalogDetail',settings:{},children:[]}]}]}]
    for(const parent of ['entry','detail']) assert.throws(()=>insertBlock(cat,fixture.block,parent))
    assert.throws(()=>insertBlock(cat,fixture.block,'cat'))
    assert.equal(validateBlockTree([{...fixture.block,children:[{id:'child',type:'text',settings:{}}]}]).valid,false)
    withFixtureIds(()=>{
      const a=createBlockSettings(type),b=createBlockSettings(type); assert.notEqual(a,b)
      const collection=type==='infoTiles'?'items':type==='demoBanner'?null:'slides'
      if(collection){assert.notEqual(a[collection],b[collection]);assert.notEqual(a[collection][0].id,b[collection][0].id);a[collection][0].title='Changed';assert.notEqual(b[collection][0].title,'Changed')}
    })
  })
}
