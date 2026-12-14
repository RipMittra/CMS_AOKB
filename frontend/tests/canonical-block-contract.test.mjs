import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import { BLOCK_DEFINITIONS, BLOCK_TYPES, LEGACY_CORE_TYPES, getBlockContract, getCoreBlockDefinition, createContractDefaults } from '../app/shared/blocks/definitions.js'
import { buildRegistry } from '../app/shared/blocks/registry.js'
import { createBlockFromContract, createCompatibleBlock } from '../app/shared/blocks/factory.js'
import { createBlockSettings } from '../app/stores/pageBuilderDefaults.js'
import { getAvailableBlocks } from '../app/shared/blocks/palette.js'
import { getLayoutDefinition, createLayout } from '../app/shared/blocks/layouts.js'
import { ALLOWED_TYPES, validateBlockTree } from '../app/shared/blocks/tree.js'
import { readDocument } from '../app/shared/pageDocument.js'

// Captured before changes from aokb-cms-catalog-block-contract.zip.
const baseline = JSON.parse(readFileSync(new URL('./fixtures/canonical-factory-baseline.json', import.meta.url), 'utf8'))
const wrap = (type, block) => type === 'catalogEntry' ? [{...createLayout('catalog','root'),children:[block]}] : type === 'catalogDetail' ? [{...createLayout('catalog','root'),children:[{...createLayout('catalogEntry','entry'),children:[block]}]}] : [block]
function stableIds(fn) {
  const old = Object.getOwnPropertyDescriptor(globalThis,'crypto')
  let n=0
  Object.defineProperty(globalThis,'crypto',{configurable:true,value:{randomUUID:()=>`canonical-${++n}`}})
  try {return fn()} finally {if(old)Object.defineProperty(globalThis,'crypto',old);else delete globalThis.crypto}
}

test('canonical registry covers all types; legacy is a projection of the same definitions',()=>{
  assert.equal(BLOCK_TYPES.length,35)
  assert.equal(Object.isFrozen(BLOCK_DEFINITIONS),true)
  assert.deepEqual(ALLOWED_TYPES,[...BLOCK_TYPES])
  assert.deepEqual(new Set(getAvailableBlocks(true).map(b=>b.type)),new Set(BLOCK_TYPES))
  for(const type of BLOCK_TYPES) {
    assert.equal(getBlockContract(type),BLOCK_DEFINITIONS[type])
    assert.equal(getBlockContract(type).type,type)
    assert.equal(getCoreBlockDefinition(type),LEGACY_CORE_TYPES.includes(type)?BLOCK_DEFINITIONS[type]:null)
  }
})
test('registries reject duplicates, missing and unexpected registrations',()=>{
  assert.throws(()=>buildRegistry([{type:'text'},{type:'text'}]),/duplicate key text/)
  assert.throws(()=>buildRegistry([{type:'text'}],{expectedKeys:['heading']}),/missing \[heading\]; unexpected \[text\]/)
  assert.throws(()=>buildRegistry([{type:'__proto__'}]),/invalid key/)
  const valid=buildRegistry([{type:'text'}],{expectedKeys:['text']})
  assert.equal(valid.constructor,undefined)
  assert.equal(Object.isFrozen(valid),true)
})
test('unknown keys are not contracts, layouts or new factory inputs',()=>{
  for(const type of ['constructor','toString','__proto__','hasOwnProperty','unknown-block-type',null,[],{}]) {
    assert.equal(getBlockContract(type),null)
    assert.equal(getCoreBlockDefinition(type),null)
    assert.equal(getLayoutDefinition(type),null)
    assert.equal(createContractDefaults(type),null)
    assert.throws(()=>createBlockFromContract(type,'x'),/Unknown block type/)
  }
  assert.throws(()=>createBlockFromContract('heading',' '),/Block id/)
})
for(const {type,title} of getAvailableBlocks(true)) {
  test(`${type}: canonical factory preserves production block shape and creates valid independent data`,()=>{
    const expected=stableIds(()=>createCompatibleBlock(type,'x',createBlockSettings(type),title))
    const actual=stableIds(()=>createBlockFromContract(type,'x'))
    assert.deepEqual(expected,baseline[type][0])
    assert.deepEqual(actual,baseline[type][0])
    assert.deepEqual(stableIds(()=>createBlockFromContract(type,'x',{title:'Custom'})),baseline[type][1])
    assert.deepEqual(stableIds(()=>createCompatibleBlock(type,'x',createBlockSettings(type),'Custom')),baseline[type][1])
    assert.deepEqual(stableIds(()=>createBlockFromContract(type,'x',{title:undefined})),baseline[type][2])
    assert.deepEqual(stableIds(()=>createCompatibleBlock(type,'x',createBlockSettings(type),undefined)),baseline[type][2])
    assert.equal(validateBlockTree(wrap(type,actual)).valid,true)
    assert.doesNotThrow(()=>readDocument({schemaVersion:1,blocks:wrap(type,actual)}))
    const direct={id:'direct',type,settings:createContractDefaults(type)}
    assert.doesNotThrow(()=>readDocument({schemaVersion:1,blocks:wrap(type,direct)}))
    const second=stableIds(()=>createBlockFromContract(type,'y'))
    assert.notEqual(actual.settings,second.settings)
    actual.settings.title='Changed'; assert.notEqual(second.settings.title,'Changed')
    if(actual.children) { assert.notEqual(actual.children,second.children); actual.children.push({id:'extra'}); assert.equal(second.children.some(c=>c.id==='extra'),false) }
  })
}
