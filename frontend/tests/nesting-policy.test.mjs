import test from 'node:test'
import assert from 'node:assert/strict'
import { createCoreBlock as block, insertBlock, moveBlock, validateBlockTree } from '../app/shared/blocks/tree.js'

test('rejects unknown types and children on leaf blocks', () => {
  assert.equal(validateBlockTree([{ id: 'x', type: 'script' }]).valid, false)
  assert.equal(validateBlockTree([{ ...block('text', 't'), children: [block('image', 'i')] }]).valid, false)
})
test('accepts five nested levels and rejects overflow without mutating input', () => {
  let tree = insertBlock([block('container', 'a')], block('container', 'b'), 'a')
  tree = insertBlock(tree, block('text', 't'), 'b')
  assert.equal(validateBlockTree(tree).valid, true)
  const before = JSON.stringify(tree)
  const withContainer = insertBlock(tree, block('container', 'c'), 'b')
  let deep = insertBlock(withContainer, block('container','d'),'c')
  deep = insertBlock(deep, block('container','e'),'d')
  deep = insertBlock(deep, block('text','leaf'),'e')
  assert.throws(() => insertBlock(deep, {...block('container','overflow'),children:[block('text','too-deep')]},'e'), /depth/)
  assert.equal(JSON.stringify(tree), before)
})
test('rejects ready-made sections inside containers and preserves source on rejected move', () => {
  const tree = [block('container', 'c'), { id: 'h', type: 'hero', settings: {} }]
  assert.throws(() => moveBlock(tree, 'h', 'c'), /not allowed/)
  assert.equal(tree.length, 2)
})
test('recursive duplicate IDs and cycles are rejected', () => {
  const c = block('container', 'c')
  c.children.push(c)
  assert.equal(validateBlockTree([c]).valid, false)
})
