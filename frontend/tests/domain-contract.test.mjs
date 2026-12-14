import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { getBlockContract, createContractDefaults, getCoreBlockDefinition } from '../app/shared/blocks/definitions.js'
import { createBlockSettings } from '../app/stores/pageBuilderDefaults.js'
import { createCompatibleBlock } from '../app/shared/blocks/catalog.js'
import { validateBlockTree, insertBlock } from '../app/shared/blocks/tree.js'
import { validSectionFields } from '../app/shared/sectionFields.js'
import { getAvailableBlocks } from '../app/shared/blocks/palette.js'
import { readDocument, writeDocument, toEditorBlocks } from '../app/shared/pageDocument.js'
const baseline = JSON.parse(readFileSync(new URL('./fixtures/domain-contract-baseline.json', import.meta.url), 'utf8'))
test('domain migration preserves all 35 palette entries and their order', () => assert.deepEqual(getAvailableBlocks(true), baseline.palette))
for (const fixture of baseline.blocks) {
  const {type,settings} = fixture
  test(`${type}: contract, both factory paths and original serialization`, () => {
    const contract=getBlockContract(type)
    assert.equal(contract.type,type); assert.equal(contract.rendererKey,type); assert.equal(contract.editorKey,type); assert.equal(contract.acceptsChildren,false)
    assert.equal(getCoreBlockDefinition(type),null)
    assert.deepEqual(createContractDefaults(type), contract.createCompatibleSettings ? fixture.block.settings : settings)
    assert.deepEqual(createBlockSettings(type),settings)
    assert.deepEqual(createCompatibleBlock(type,type,{},'Пользовательское имя'),fixture.partial)
    assert.deepEqual(createCompatibleBlock(type,type,{}),fixture.untitled)
    assert.deepEqual(createCompatibleBlock(type,type,createBlockSettings(type),contract.title),fixture.block)
    assert.deepEqual(writeDocument([fixture.block]),fixture.document)
    const a=createBlockSettings(type),b=createBlockSettings(type);assert.notEqual(a,b);a.title='Changed';assert.notEqual(a.title,b.title)
    if(contract.createCompatibleSettings){const x=contract.createCompatibleSettings(),y=contract.createCompatibleSettings();assert.notEqual(x,y);if(x.entries)assert.notEqual(x.entries,y.entries)}
  })
  test(`${type}: historical document acceptance, diagnostics and v1/v2 roundtrip`, () => {
    for (const row of fixture.cases) {
      const b={id:type,type,settings:row.settings}
      assert.equal(validSectionFields(type,row.settings),row.fields)
      assert.deepEqual(validateBlockTree([b]),row.tree)
      if(row.error) assert.throws(()=>writeDocument([b]),{message:row.error})
      else { assert.deepEqual(writeDocument([b]),row.serialized); assert.deepEqual(writeDocument(toEditorBlocks(row.serialized)),row.roundtrip); assert.deepEqual(readDocument({blocks:[b]}),row.legacy) }
    }
  })
  test(`${type}: catalog insertion and leaf policy are unchanged`, () => {
    const cat=[{id:'cat',type:'catalog',settings:{},children:[{id:'entry',type:'catalogEntry',settings:{},children:[{id:'detail',type:'catalogDetail',settings:{},children:[]}]}]}]
    for(const [parent,outcome] of Object.entries(fixture.nesting)){
      if(outcome.error) assert.throws(()=>insertBlock(cat,fixture.block,parent),{message:outcome.error})
      else assert.deepEqual(insertBlock(cat,fixture.block,parent),outcome.result)
    }
    assert.equal(validateBlockTree([{...fixture.block,children:[{id:'child',type:'text',settings:{}}]}]).valid,false)
  })
}
