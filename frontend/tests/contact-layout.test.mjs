import { test } from 'node:test'
import assert from 'node:assert/strict'
import { register } from 'node:module'
import { createSSRApp, h, ref } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { writeDocument, toEditorBlocks } from '../app/shared/pageDocument.js'
import { isContactsPage } from '../app/shared/contactDirectory.js'

register('./domain-sfc-loader.mjs', import.meta.url)
const { default: Directory } = await import('../app/components/Blocks/domain/contacts/ContactDirectory.vue')
const entries = Array.from({ length: 5 }, (_, i) => ({
  id: 'entry-' + i, name: 'Unit ' + i, address: '', hours: '', phone: '+7 (4162) 222-888',
}))
globalThis.usePublishedContacts = () => ({
  data: ref([{ type: 'contactDirectory', settings: { siteContacts: true, entries } }]), error: ref(null),
})
async function render(settings, contacts = false) {
  const app = createSSRApp(Directory, { settings, blockId: 'test' })
  app.provide('isContactsPage', ref(contacts))
  app.component('NuxtLink', () => h('a'))
  app.component('UIcon', () => h('i'))
  return renderToString(app)
}

test('published contacts default to tiles, explicit modes override page defaults', async () => {
  assert.ok(isContactsPage({ draftPath: '/contacts/' }))
  assert.ok(!isContactsPage({ draftPath: '/other/contacts/' }))
  const selected = { contactMode: 'selected', selectedContactIds: entries.map(e => e.id) }
  const html = await render(selected, true)
  assert.doesNotMatch(html, /contact-list/)
  assert.match(html, /Найдено 5 из 5/)
  assert.match(html, /tel:\+74162222888/)
  assert.match(await render({ entries }), /contact-list/)
  assert.match(await render({ entries, contactLayout: 'auto' }, true), /contact-list/)
  assert.match(await render({ entries: entries.slice(0, 1), contactLayout: 'list' }, true), /contact-list/)
  assert.doesNotMatch(await render({ entries, contactLayout: 'tiles', searchable: false }), /contact-list|type="search"/)
  assert.match(await render({ entries: entries.slice(0, 2) }), /--contact-columns:2/)
})

test('contact layout survives document conversion and rejects invalid values', () => {
  const doc = contactLayout => writeDocument([{ id: 'test', type: 'contactDirectory', settings: { entries, contactLayout } }])
  for (const mode of ['auto', 'tiles', 'list']) assert.equal(toEditorBlocks(doc(mode))[0].settings.contactLayout, mode)
  assert.throws(() => doc('invalid'))
})
