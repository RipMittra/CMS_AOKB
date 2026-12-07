import test from 'node:test'
import assert from 'node:assert/strict'
import { tileColor, tileGrid } from '../app/shared/blocks/infoTiles.js'
import { effectiveSettings } from '../app/shared/blockStyles.js'
import { toEditorBlocks, writeDocument } from '../app/shared/pageDocument.js'

test('saved tile grid, content and card colors still resolve after document round trip', () => {
  const settings = {
    title: 'Пациентам', description: 'Разделы сайта', columns: 4, tileSize: 'large',
    items: [{ id: 'card-1', title: 'Контакты', textColor: '#244466', actionUrl: '/contacts' }],
    responsive: { desktop: { columns: 2 } },
  }
  const [block] = toEditorBlocks(writeDocument([{ id: 'tiles', type: 'infoTiles', settings }]))
  assert.deepEqual(tileGrid(block.settings), { columns: 4, size: 'large' })
  assert.deepEqual(tileGrid(effectiveSettings(block.settings, 'desktop')), { columns: 2, size: 'large' })
  assert.equal(tileColor(block.settings.items[0], 'textColor'), '#244466')
  assert.equal(block.settings.items[0].actionUrl, '/contacts')
  assert.equal(block.settings.description, 'Разделы сайта')
})

test('omitted or outdated grid and card appearance use renderer defaults', () => {
  assert.deepEqual(tileGrid({}), { columns: 3, size: 'normal' })
  assert.deepEqual(tileGrid({ columns: 7, tileSize: 'unknown' }), { columns: 4, size: 'normal' })
  assert.equal(tileColor({}, 'accentColor'), '#17679b')
  assert.equal(tileColor({ accentColor: 'red' }, 'accentColor'), '#17679b')
})
