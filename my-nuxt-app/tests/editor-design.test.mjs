import test from 'node:test'
import assert from 'node:assert/strict'
import { applyStylePreset, blockPath, blockCategory } from '../app/shared/editorDesign.js'
test('preset preserves content and device overrides, replacing linked padding consistently', () => {
 const original = { descriptionHtml:'<p>Текст</p>', paddingTop:3, responsive:{ mobile:{ fontSize:18 } } }
 const next = applyStylePreset(original, 'soft')
 assert.equal(next.descriptionHtml, original.descriptionHtml)
 assert.deepEqual(next.responsive, original.responsive)
 assert.equal(next.paddingTop,24)
 assert.equal(original.paddingTop,3)
 assert.throws(() => applyStylePreset(original, 'missing'))
})
test('selection path follows nested identity rather than duplicate titles', () => {
 const tree = [{ id:'a', type:'container', children:[{ id:'b', type:'text' }] }, { id:'c', type:'text' }]
 assert.deepEqual(blockPath(tree,'b').map(x => x.id), ['a','b'])
 assert.deepEqual(blockPath(tree,'missing'), [])
 assert.equal(blockCategory('container'), 'Структура страницы')
})
