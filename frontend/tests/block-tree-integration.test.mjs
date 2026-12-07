import test from 'node:test'
import assert from 'node:assert/strict'
import { createCoreBlock, findBlock, insertBlock, moveBlock, removeBlock, validateBlockTree } from '../app/shared/blocks/tree.js'

const seed = () => [createCoreBlock('container', 'root'), createCoreBlock('text', 'other')]

test('insert nested without changing original page', () => {
  const original = seed()
  const next = insertBlock(original, createCoreBlock('image', 'image'), 'root')
  assert.equal(original[0].children.length, 0)
  assert.equal(findBlock(next, 'image').type, 'image')
  assert.equal(validateBlockTree(next).valid, true)
})

test('move between root and container and preserve identifiers', () => {
  const next = moveBlock(seed(), 'other', 'root')
  assert.equal(next.length, 1)
  assert.equal(next[0].children[0].id, 'other')
  assert.equal(validateBlockTree(next).valid, true)
})

test('remove selected nested node, keep siblings', () => {
  const nested = insertBlock(seed(), createCoreBlock('image', 'image'), 'root')
  const { blocks, removed } = removeBlock(nested, 'image')
  assert.equal(removed, true)
  assert.equal(findBlock(blocks, 'image'), null)
  assert.equal(blocks.length, 2)
})

test('reject moving a parent inside its descendant', () => {
  const root = createCoreBlock('container', 'root')
  const child = createCoreBlock('container', 'child')
  const tree = insertBlock([root], child, 'root')
  assert.throws(() => moveBlock(tree, 'root', 'child'), /Cannot move/)
})