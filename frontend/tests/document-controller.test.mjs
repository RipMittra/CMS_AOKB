import test from 'node:test'
import assert from 'node:assert/strict'
import { ref, effectScope } from 'vue'
import { createDocumentController } from '../app/shared/documentController.js'
function setup(t,limit=50) {
 const scope=effectScope();t.after(()=>scope.stop())
 const pages=ref([{id:'a',blocks:[]},{id:'b',blocks:[]}]),currentPageId=ref('a')
 let sequence=0
 const createId=()=>`id-${++sequence}`
 const c=scope.run(()=>createDocumentController({pages,currentPageId,createId,historyLimit:limit,createBlock:info=>({id:createId(),type:info.type,settings:{},...(info.type==='container'?{children:[]}: {})})}))
 return {c,pages,currentPageId}
}
test('explicit page address never mutates active page',t=>{
 const {c,pages}=setup(t)
 c.insert({type:'text'},null,undefined,'b')
 assert.equal(pages.value[0].blocks.length,0)
 assert.equal(pages.value[1].blocks.length,1)
 c.travel(-1,'b');assert.equal(pages.value[1].blocks.length,0)
})
test('undo redo branch and history are isolated per page',t=>{
 const {c,pages,currentPageId}=setup(t)
 const a=c.insert({type:'text'})
 c.update(a.id,n=>({...n,settings:{description:'one'}}))
 c.travel(-1);assert.equal(c.canRedo.value,true)
 c.update(a.id,n=>({...n,settings:{description:'two'}}))
 assert.equal(c.canRedo.value,false)
 currentPageId.value='b';assert.equal(c.canUndo.value,false)
 c.insert({type:'image'});c.travel(-1)
 assert.equal(pages.value[0].blocks[0].settings.description,'two')
})
test('invalid replacement does not change document or history',t=>{
 const {c,pages}=setup(t)
 c.insert({type:'text'})
 const before=JSON.stringify(pages.value)
 assert.throws(()=>c.commit([{id:'x',type:'script'}]))
 assert.equal(JSON.stringify(pages.value),before)
 c.travel(-1);assert.equal(pages.value[0].blocks.length,0)
})
test('ancestor locks protect descendants, unlock only changes target lock',t=>{
 const {c}=setup(t)
 const parent=c.insert({type:'container'}), child=c.insert({type:'text'},parent.id)
 c.update(parent.id,n=>({...n,locked:true}))
 assert.throws(()=>c.remove(child.id),/заблокирован/)
 assert.throws(()=>c.update(child.id,n=>({...n,locked:false}),undefined,true),/заблокирован/)
 c.update(parent.id,n=>({...n,locked:false}),undefined,true)
 c.remove(child.id)
})
test('duplication recursively regenerates IDs and is undone as one action',t=>{
 const {c,pages}=setup(t)
 const p=c.insert({type:'container'});c.insert({type:'text'},p.id)
 const copy=c.duplicate(p.id)
 assert.notEqual(copy.children[0].id,pages.value[0].blocks[0].children[0].id)
 c.travel(-1);assert.equal(pages.value[0].blocks.length,1)
})
test('remote hydration rebases history and bounded history stops at retained baseline',t=>{
 const {c,pages}=setup(t,3)
 for(let i=0;i<5;i++)c.insert({type:'text'})
 c.travel(-1);c.travel(-1);assert.equal(c.canUndo.value,false)
 pages.value[0].blocks=[]
 assert.equal(c.canRedo.value,false)
 assert.equal(c.canUndo.value,false)
})

test('rich text updates group by field and pause, preserving the latest draft', t => {
 const { c, pages } = setup(t)
 t.mock.timers.enable({ apis: ['Date'] })
 const block = c.insert({ type: 'text' })
 const firstField = Symbol()
 const secondField = Symbol()
 const edit = (descriptionHtml, group) => c.update(block.id, node => ({
   ...node, settings: { descriptionHtml },
 }), undefined, false, group)
 const content = () => pages.value[0].blocks[0].settings.descriptionHtml

 edit('<p>А</p>', firstField)
 t.mock.timers.tick(200)
 edit('<p>Аб</p>', firstField)
 t.mock.timers.tick(800)
 edit('<p>Абв</p>', firstField)
 edit('<p>Г</p>', secondField)

 c.travel(-1); assert.equal(content(), '<p>Абв</p>')
 c.travel(-1); assert.equal(content(), '<p>Аб</p>')
 c.travel(-1); assert.equal(content(), undefined)
 c.travel(1); assert.equal(content(), '<p>Аб</p>')
})
