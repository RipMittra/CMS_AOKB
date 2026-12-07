import test from 'node:test'
import assert from 'node:assert/strict'
import { getCoreMetadata, createCompatibleBlock } from '../app/shared/blocks/catalog.js'
import { validateBlockTree } from '../app/shared/blocks/tree.js'

test('core metadata is available without loading Vue components', () => {
  assert.equal(getCoreMetadata('text').category, 'content')
  assert.equal(getCoreMetadata('container').acceptsChildren, true)
  assert.equal(getCoreMetadata('news'), null)
})

test('legacy settings survive factory migration', () => {
  const legacy = { title: 'Existing', align: 'center' }
  const text = createCompatibleBlock('text', 't', legacy, 'Custom title')
  assert.equal(text.settings.align, 'center')
  assert.equal(text.settings.title, 'Existing')
  assert.equal(text.name, 'Custom title')
  const news = createCompatibleBlock('news', 'n', { title: 'News' }, 'Новости')
  assert.deepEqual(news.settings, { title: 'News' })
  assert.equal(news.schemaVersion, undefined)
})

test('new containers have children and independent defaults', () => {
  const a = createCompatibleBlock('container', 'a', {}, 'Контейнер')
  const b = createCompatibleBlock('container', 'b', {}, 'Контейнер')
  a.children.push(createCompatibleBlock('image', 'i', { src: '/x.jpg' }))
  assert.equal(b.children.length, 0)
  assert.equal(validateBlockTree([a, b]).valid, true)
})
