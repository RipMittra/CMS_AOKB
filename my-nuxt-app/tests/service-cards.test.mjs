import test from 'node:test'
import assert from 'node:assert/strict'
import { readServiceItems, serviceLink } from '../app/shared/blocks/services.js'
import { writeDocument, toEditorBlocks } from '../app/shared/pageDocument.js'

const reload = settings => toEditorBlocks(writeDocument([{ id: 'services', type: 'services', settings }]))[0].settings

test('service cards distinguish omitted content from an explicitly empty saved list', () => {
  assert.equal(readServiceItems(reload({ title: 'Услуги' })).length, 4)
  assert.deepEqual(readServiceItems(reload({ items: [] })), [])
  const items = [{ id: 'custom', title: 'Как записаться', url: '/contacts' }]
  assert.deepEqual(readServiceItems(reload({ items })), items)
})

test('service navigation accepts local, anchor and HTTP links and ignores unusable URLs', () => {
  assert.equal(serviceLink('/contacts'), '/contacts')
  assert.equal(serviceLink('#contacts'), '#contacts')
  assert.equal(serviceLink('https://example.com/info'), 'https://example.com/info')
  for (const value of ['', '//example.com', '/\\example.com', '/\n/host', 'javascript:alert(1)', 'data:text/plain,test', 'https://', 'https://user@example.com']) {
    assert.equal(serviceLink(value), '')
  }
})
