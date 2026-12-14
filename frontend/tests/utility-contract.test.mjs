import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { getBlockContract, createContractDefaults, getCoreBlockDefinition } from '../app/shared/blocks/definitions.js'
import { createBlockSettings } from '../app/stores/pageBuilderDefaults.js'
import { createCompatibleBlock } from '../app/shared/blocks/catalog.js'
import { validateBlockTree, insertBlock } from '../app/shared/blocks/tree.js'
import { validTable } from '../app/shared/blocks/layouts.js'
import { validSectionFields } from '../app/shared/sectionFields.js'
import { getAvailableBlocks } from '../app/shared/blocks/palette.js'
import { readDocument, writeDocument, toEditorBlocks } from '../app/shared/pageDocument.js'
const baseline = JSON.parse(readFileSync(new URL('./fixtures/utility-contract-baseline.json', import.meta.url), 'utf8'))
test('all 35 palette entries retain order and metadata', () => assert.deepEqual(getAvailableBlocks(true), baseline.palette))
for (const fixture of baseline.blocks) {
  const {type, meta, settings} = fixture
  test(`${type}: contract, historical factory defaults and insertion retain exact shape`, () => {
    const contract = getBlockContract(type)
    assert.equal(contract.type, type)
    assert.equal(contract.rendererKey, type)
    assert.equal(contract.editorKey, type)
    assert.equal(contract.acceptsChildren, false)
    assert.equal(getCoreBlockDefinition(type), null)
    assert.deepEqual(createContractDefaults(type), type === 'table' ? fixture.block.settings : settings)
    assert.deepEqual(createBlockSettings(type), settings)
    assert.notEqual(createContractDefaults(type), createContractDefaults(type))
    assert.deepEqual(createCompatibleBlock(type,type,{},'Пользовательское имя'),fixture.partial)
    assert.deepEqual(createCompatibleBlock(type,type,createBlockSettings(type),meta.title),fixture.block)
    assert.deepEqual(writeDocument([fixture.block]),fixture.document)
  })
  test(`${type}: historic settings, diagnostics and document serialization`, () => {
    for (const [index, row] of fixture.cases.entries()) {
      const block = {id:type,type,settings:row.settings}
      // Preserve the historic fixture; its only intentional change is Unicode counting.
      if (type === 'table' && index === 13) {
        assert.equal(row.backend,true)
        assert.equal(row.tree.valid,false)
        assert.equal(validSectionFields(type,row.settings),true)
        assert.deepEqual(validateBlockTree([block]),{valid:true,errors:[],count:1})
        const expected={schemaVersion:2,blocks:[{id:type,type,name:type,data:row.settings,style:{},responsive:{}}]}
        assert.deepEqual(writeDocument([block]),expected)
        assert.deepEqual(writeDocument(toEditorBlocks(expected)),expected)
        continue
      }
      assert.equal(validSectionFields(type,row.settings),row.fields)
      assert.deepEqual(validateBlockTree([block]),row.tree)
      if (row.error) assert.throws(()=>writeDocument([block]), {message:row.error})
      else {
        assert.deepEqual(writeDocument([block]),row.serialized)
        assert.deepEqual(writeDocument(toEditorBlocks(row.serialized)),row.roundtrip)
        assert.deepEqual(readDocument({blocks:[block]}),row.legacy)
      }
    }
  })
  test(`${type}: insertion in catalog and leaf policy remain compatible`, () => {
    const cat=[{id:'cat',type:'catalog',settings:{},children:[{id:'entry',type:'catalogEntry',settings:{},children:[{id:'detail',type:'catalogDetail',settings:{},children:[]}]}]}]
    for (const parent of ['entry','detail']) assert.equal(validateBlockTree(insertBlock(cat,fixture.block,parent)).valid,true)
    assert.throws(()=>insertBlock(cat,fixture.block,'cat'))
    assert.equal(validateBlockTree([{...fixture.block,children:[{id:'child',type:'text',settings:{}}]}]).valid,false)
  })
}
test('table compatibility factory allocates independent rows; old exported validator delegates to contract', () => {
  const a=createCompatibleBlock('table','a',{},'ignored'), b=createCompatibleBlock('table','b',{},'ignored')
  a.settings.rows[0][0]='changed'
  assert.equal(b.settings.rows[0][0],'Заголовок 1')
  assert.equal(getBlockContract('table').treeValidation.validate,validTable)
  assert.equal(validTable({rows:Array.from({length:50},()=>Array(12).fill('x'.repeat(10000)))}),true)
})
