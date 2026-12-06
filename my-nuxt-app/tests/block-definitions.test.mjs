import test from 'node:test'
import assert from 'node:assert/strict'
import { CORE_TYPES, validateBlockTree } from '../app/shared/blocks/tree.js'
import {
  getCoreBlockDefinitions, getCoreBlockDefinition,
  createDefinedBlock, validateCoreBlock, validateCoreBlocksInTree,
} from '../app/shared/blocks/definitions.js'

test('core definitions match the existing tree API', () => {
  assert.deepEqual(getCoreBlockDefinitions().map(x => x.type).sort(), [...CORE_TYPES].sort())
  assert.equal(getCoreBlockDefinition('news'), null)
})

test('factory creates independent defaults and valid nested containers', () => {
  const a = createDefinedBlock('infoTiles', 'a')
  const b = createDefinedBlock('infoTiles', 'b')
  a.settings.items.push({ title: 'Changed' })
  assert.equal(b.settings.items.length, 0)
  const container = createDefinedBlock('container', 'parent')
  container.children.push(createDefinedBlock('text', 'child'))
  assert.equal(validateBlockTree([container]).valid, true)
  assert.equal(validateCoreBlocksInTree([container]).valid, true)
})

test('validates new settings but does not reject legacy blocks', () => {
  assert.equal(validateCoreBlock({ type: 'container', settings: { columns: 5 } }).valid, false)
  assert.equal(validateCoreBlock({ type: 'text', settings: {}, children: [] }).valid, false)
  assert.equal(validateCoreBlock({ type: 'news', settings: { anything: true } }).recognized, false)
  assert.equal(validateCoreBlocksInTree([{ id: 'n', type: 'news', settings: {} }]).valid, true)
  assert.equal(validateCoreBlock({ type: 'text', settings: { title: 'Existing' } }).valid, true)
})
