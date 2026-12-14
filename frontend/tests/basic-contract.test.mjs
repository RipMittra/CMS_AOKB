import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { getBlockContract, createContractDefaults, createDefinedBlock } from '../app/shared/blocks/definitions.js'
import { createBlockSettings } from '../app/stores/pageBuilderDefaults.js'
import { createCompatibleBlock } from '../app/shared/blocks/catalog.js'
import { createCoreBlock, validateBlockTree, insertBlock } from '../app/shared/blocks/tree.js'
import { validSectionFields } from '../app/shared/sectionFields.js'
import { getAvailableBlocks } from '../app/shared/blocks/palette.js'
import { readDocument, writeDocument, toEditorBlocks } from '../app/shared/pageDocument.js'
const baseline = JSON.parse(readFileSync(new URL('./fixtures/basic-contract-baseline.json', import.meta.url), 'utf8'))
for (const fixture of baseline) {
  const { type, title, settings } = fixture
  test(`${type}: contract and both legacy creation paths match the pre-migration snapshot`, () => {
    const contract = getBlockContract(type)
    assert.equal(contract.type, type)
    assert.equal(contract.rendererKey, type)
    assert.equal(contract.editorKey, type)
    assert.equal(contract.acceptsChildren, false)
    assert.deepEqual(createContractDefaults(type), settings)
    assert.deepEqual(createBlockSettings(type), settings)
    assert.notEqual(createContractDefaults(type), createContractDefaults(type))
    assert.deepEqual(createCoreBlock(type,type),fixture.core)
    assert.deepEqual(createDefinedBlock(type,type),fixture.defined)
    assert.deepEqual(createCompatibleBlock(type,type,{},title),fixture.partial)
    assert.deepEqual(createCompatibleBlock(type,type,createBlockSettings(type),title),fixture.block)
    assert.equal(getAvailableBlocks().find(row=>row.type===type).title,title)
  })
  test(`${type}: frontend acceptance and v1/v2 roundtrip retain historical fields`, () => {
    for (const [index, row] of fixture.cases.entries()) {
      const block = {id:type,type,settings:row.settings}
      // Historic case 9 used UTF-16 units. It is valid under the server's Unicode limit.
      if (type === 'heading' && index === 9) {
        assert.equal(row.backend, true)
        assert.equal(row.tree, false)
        assert.equal(validSectionFields(type,row.settings),true)
        assert.equal(validateBlockTree([block]).valid,true)
        const expected={schemaVersion:2,blocks:[{id:type,type,name:type,data:row.settings,style:{},responsive:{}}]}
        assert.deepEqual(writeDocument([block]),expected)
        assert.deepEqual(writeDocument(toEditorBlocks(expected)),expected)
        continue
      }
      assert.equal(validSectionFields(type,row.settings),row.fields)
      assert.equal(validateBlockTree([block]).valid,row.tree)
      const serialize = () => {
        const v2 = writeDocument([block])
        return { serialized: v2, roundtrip: writeDocument(toEditorBlocks(v2)), legacy: readDocument({blocks:[block]}) }
      }
      if (row.serializationError) assert.throws(serialize, {message:row.serializationError})
      else assert.deepEqual(serialize(), {serialized:row.serialized,roundtrip:row.roundtrip,legacy:row.legacy})
    }
    assert.deepEqual(writeDocument([fixture.block]),fixture.document)
  })
  test(`${type}: insertion inside catalog and leaf policy remain compatible`, () => {
    const cat=[{id:'cat',type:'catalog',settings:{},children:[{id:'entry',type:'catalogEntry',settings:{},children:[{id:'detail',type:'catalogDetail',settings:{},children:[]}]}]}]
    const block=createCompatibleBlock(type,type,createBlockSettings(type),title)
    for (const parent of ['entry','detail']) assert.equal(validateBlockTree(insertBlock(cat,block,parent)).valid,true)
    assert.throws(()=>insertBlock(cat,block,'cat'))
    assert.equal(validateBlockTree([{...block,children:[{id:'child',type:'text',settings:{}}]}]).valid,false)
  })
}
