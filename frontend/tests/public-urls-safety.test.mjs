import test from 'node:test'
import assert from 'node:assert/strict'
import { compactQuery, compactUrl, displayLinks, publicId, topicQuery } from '../app/shared/publicUrls.js'
import { tabQueryKey, resolveContentPanel, contactFromHash } from '../app/shared/contentNavigation.js'
import { contactAnchor } from '../app/shared/contactDirectory.js'

test('old and short nested bookmarks select the same visible panels', () => {
  const block = 'block-7962cda5-485c-4510-9294-b8f76595573f'
  const panel = 'block-8f99dd7f-9438-4daf-8c99-5b2c8351d978'
  const topic = {parents:[[block,panel]],tabId:'block-f06b7ee8-9307-408e-9a6f-a963305efca8',
    id:'block-9cd8b61b-483a-4351-99bd-7f5feade99fb'}
  const query = {[tabQueryKey(block)]:panel,[tabQueryKey(topic.tabId)]:topic.id}
  assert.deepEqual(compactQuery(query),{tab:'directions',place:'opc'})
  assert.deepEqual(topicQuery(topic),compactQuery(query))
  for (const id of [panel,'directions']) {
    assert.equal(resolveContentPanel([{id:'first'},{id:panel}],id,'').id,panel)
    assert.equal(resolveContentPanel([{id:'first'},{id:panel,hidden:true}],id,'').id,'first')
  }
})

test('old contact fragments, external URLs, nested catalog links and HTML', () => {
  const old = '/contacts/#'+contactAnchor('main','one')
  for (const url of [old,compactUrl(old)])
    assert.equal(contactFromHash('main',[{id:'one'}],url.slice(10)).id,'one')
  const url = '/services/?catalog-transfer-e9b6de478b4a843666d4-detail=transfer-0eb82edfa80967100933&q=a%20b#x'
  const expected = '/services/?unit-detail='+publicId('transfer-0eb82edfa80967100933')+'&q=a%20b#x'
  assert.equal(compactUrl(url),expected)
  assert.equal(compactUrl(expected),expected)
  assert.equal(compactUrl('https://example.org'+url),'https://example.org'+url)
  assert.equal(displayLinks('<a href="'+url+'">x</a>'),'<a href="'+expected.replace('&','&amp;')+'">x</a>')
  assert.equal(compactUrl('/?tab_ffffff=x'),'/?tab_ffffff=x')
})
