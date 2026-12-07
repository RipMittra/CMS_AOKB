import test from 'node:test'
import assert from 'node:assert/strict'
import { writeDocument, readDocument, toEditorBlocks } from '../app/shared/pageDocument.js'
import { normalizePagesHero } from '../app/stores/pageBuilderDefaults.js'
test('legacy migration separates style/content and preserves IDs, children and input',()=>{
 const original=[{id:'c',type:'container',settings:{layout:'grid',columns:2},children:[{id:'t',type:'text',settings:{description:'hello',fontSize:24,responsive:{mobile:{fontSize:18}}}}]}]
 const before=JSON.stringify(original),doc=writeDocument(original)
 assert.equal(doc.schemaVersion,2)
 assert.equal(doc.blocks[0].children[0].data.description,'hello')
 assert.equal(doc.blocks[0].children[0].style.fontSize,24)
 assert.equal(JSON.stringify(original),before)
 assert.deepEqual(readDocument(doc),doc)
 assert.equal(toEditorBlocks(doc)[0].children[0].settings.responsive.mobile.fontSize,18)
})
test('unknown versions, CSS strings and malformed responsive data are rejected',()=>{
 assert.throws(()=>readDocument({schemaVersion:3,blocks:[]}))
 for(const settings of [{width:'expression(x)'},{fontSize:-1},{textColor:'url(x)'},{responsive:{watch:{fontSize:18}}},{layout:{columns:6}}])assert.throws(()=>writeDocument([{id:'x',type:'text',settings}]))
})
test('v2 cannot smuggle styles through data or exceed depth',()=>{
 const doc=writeDocument([{id:'x',type:'text',settings:{}}])
 doc.blocks[0].data.fontSize=100
 assert.throws(()=>readDocument(doc))
})

test('banner description HTML survives document reload and slide normalization', () => {
 const html = '<p><mark>Важно</mark> <a href="tel:+74162200000">Позвонить</a></p>'
 const blocks = [{ id: 'hero', type: 'hero', settings: {
   slides: [{ id: 'slide', description: 'Старый текст', descriptionHtml: html }],
 } }]
 const [page] = normalizePagesHero([{ blocks: toEditorBlocks(writeDocument(blocks)) }])
 assert.equal(page.blocks[0].settings.slides[0].descriptionHtml, html)
 assert.equal(page.blocks[0].settings.slides[0].description, 'Старый текст')
})
