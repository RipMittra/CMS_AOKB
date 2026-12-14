import test from 'node:test'
import assert from 'node:assert/strict'
import { validationParityCases } from './validation-parity-cases.mjs'
import { readDocument, writeDocument, toEditorBlocks } from '../app/shared/pageDocument.js'
import { validateBlockTree } from '../app/shared/blocks/tree.js'
import { getBlockContract } from '../app/shared/blocks/definitions.js'
import { boundedString } from '../app/shared/blocks/validation.js'

const cases = validationParityCases()
// Keep the test output compact: each group tests both document formats and all fields.
const groups = new Map()
for (const row of cases) {
  const key=row.name.split(/[:-]/)[0]
  if(!groups.has(key))groups.set(key,[])
  groups.get(key).push(row)
}
for (const [name,rows] of groups) test(`shared validation: ${name} (${rows.length} scenarios)`,()=>{
  for(const row of rows) {
    if (!row.accepted) { assert.throws(()=>readDocument(row.document),undefined,row.name); continue }
    const normalized=readDocument(row.document)
    assert.deepEqual(readDocument(normalized),normalized,row.name)
    assert.deepEqual(writeDocument(toEditorBlocks(normalized)),normalized,row.name)
    if(row.name.startsWith('null-name'))assert.equal(normalized.blocks[0].name,null)
  }
})

test('Unicode length counts code points, not code units or graphemes',()=>{
  assert.equal(boundedString('😀',1),true)
  assert.equal(boundedString('e\u0301',1),false)
  assert.equal(boundedString('e\u0301',2),true)
  assert.equal(boundedString('',0),true)
  assert.equal(boundedString(null,1),false)
})

test('contact tree rules are supplied by the contracts and retain diagnostic ordering',()=>{
  const directory=getBlockContract('contactDirectory')
  assert.equal(directory.treeValidation.length,2)
  const map=getBlockContract('contactMap')
  assert.equal(typeof map.treeValidation.validate,'function')
  const result=validateBlockTree([{id:'c',type:'contactDirectory',settings:{entries:[{}],siteContacts:'true'}}])
  assert.deepEqual(result.errors,['blocks[0]: invalid contact directory','blocks[0]: invalid site contacts flag'])
  assert.deepEqual(validateBlockTree([{id:'m',type:'contactMap',settings:{}}]).errors,['blocks[0]: invalid contact map settings'])
  assert.equal(validateBlockTree([{id:'c',type:'contactDirectory',settings:42}]).valid,false)
})
