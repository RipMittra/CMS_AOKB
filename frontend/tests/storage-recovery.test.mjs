import test from 'node:test'
import assert from 'node:assert/strict'
import { ref,effectScope } from 'vue'
import { loadPages,setupPageBuilderStorage } from '../app/stores/pageBuilderStorage.js'
test('backup quota failure does not discard readable drafts',t=>{
 const oldWindow=globalThis.window,oldStorage=globalThis.localStorage
 t.after(()=>{globalThis.window=oldWindow;globalThis.localStorage=oldStorage})
 globalThis.window={}
 globalThis.localStorage={getItem:key=>key==='aokb-pages-v1'?JSON.stringify([{id:'safe',title:'Моя страница',blocks:[]}]):null,setItem:()=>{throw new Error('Quota')}}
 const issues=[];const result=loadPages((message,blocked)=>issues.push(blocked))
 assert.equal(result[0].id,'safe');assert.deepEqual(issues,[false])
})
test('recovery lock prevents initial and subsequent autosave',t=>{
 const scope=effectScope();let writes=0
 const oldWindow=globalThis.window,oldStorage=globalThis.localStorage
 t.after(()=>{scope.stop();globalThis.window=oldWindow;globalThis.localStorage=oldStorage})
 globalThis.window={addEventListener(){},removeEventListener(){}}
 globalThis.localStorage={setItem:key=>{if(key==='aokb-pages-v1')writes++}}
 const pages=ref([{id:'p',title:'fallback',blocks:[]}])
 scope.run(()=>setupPageBuilderStorage({pages,currentPageId:ref('p'),selectPage(){},storageBlocked:ref(true)}))
 pages.value[0].title='edit';assert.equal(writes,0)
})
