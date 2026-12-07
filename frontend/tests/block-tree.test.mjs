import test from 'node:test'
import assert from 'node:assert/strict'
import { createCoreBlock, getMoveDestinations, insertBlock, moveBlock, findBlock, removeBlock, validateBlockTree, normalizeBlockTree } from '../app/shared/blocks/tree.js'
import { createLayout } from '../app/shared/blocks/layouts.js'

test('move destinations respect nesting, type, and inherited locks', () => {
  const section = createLayout('section', 'source')
  section.children.push(createCoreBlock('text', 'text'), createLayout('section', 'descendant'))
  const target = createLayout('section', 'target')
  target.children.push(createLayout('section', 'nested'))
  const locked = { ...createLayout('section', 'locked'), locked: true, children: [createLayout('section', 'locked-child')] }
  const blocks = [section, target, locked, createLayout('tabs', 'tabs')]
  const destinations = id => getMoveDestinations(blocks, id).map(item => item.parentId)
  assert.deepEqual(destinations('text'), [null, 'descendant', 'target', 'nested'])
  assert.deepEqual(destinations('source'), ['target', 'nested', 'tabs'])
  assert.deepEqual(destinations('locked-child'), [])
  for (const parentId of destinations('source')) {
    assert.equal(validateBlockTree(moveBlock(blocks, 'source', parentId)).valid, true)
  }
})

test('legacy flat block remains valid', () => {
  const blocks = [{ id: 'old', type: 'text', name: 'Текст', settings: { description: 'hello' } }]
  assert.equal(validateBlockTree(blocks).valid, true)
  assert.deepEqual(normalizeBlockTree(blocks)[0].settings, blocks[0].settings)
})
test('nested container supports insertion, move and removal without mutation', () => {
  const original = [createCoreBlock('container', 'c'), createCoreBlock('text', 't')]
  const inserted = insertBlock(original, createCoreBlock('image', 'i'), 'c')
  assert.equal(original[0].children.length, 0)
  assert.equal(findBlock(inserted, 'i').type, 'image')
  const moved = moveBlock(inserted, 't', 'c')
  assert.deepEqual(moved[0].children.map(x => x.id), ['i', 't'])
  assert.equal(validateBlockTree(moved).valid, true)
  assert.equal(removeBlock(moved, 'i').removed, true)
  assert.throws(() => moveBlock(moved, 'c', 'c'))
})
test('duplicate ids and invalid nesting are rejected', () => {
  const blocks = [createCoreBlock('text', 'x')]
  assert.throws(() => insertBlock(blocks, createCoreBlock('image', 'x')))
  assert.throws(() => insertBlock(blocks, createCoreBlock('image', 'y'), 'x'))
  assert.equal(validateBlockTree([blocks[0], blocks[0]]).valid, false)
})
