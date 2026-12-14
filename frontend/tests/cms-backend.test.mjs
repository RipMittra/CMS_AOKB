import { test } from 'node:test'
import assert from 'node:assert/strict'
import { ref } from 'vue'
import { createCmsBackend, cmsFingerprint } from '../app/stores/cmsBackend.js'

const page = () => ({id:'local',title:'Draft',slug:'draft',blocks:[]})
const response = (payload,rev=1) => ({id:1,client_id:payload.client_id || '00000000-0000-0000-0000-000000000001',
  draft_revision:rev,draft:payload.changes || {title:payload.title,slug:payload.slug,parent:payload.parent,
    seo_title:payload.seo_title,seo_description:payload.seo_description,content:payload.content},
  publication:{version:0,is_active:false},permissions:{can_publish:true},status:{}})
function setup(api,initial=[page()],flush=async()=>true) {
  const pages = ref(initial)
  return {pages,...createCmsBackend({pages,currentPageId:ref('local'),flushLocal:flush},{getSession:async()=>({id:7}),...api})}
}
const tick = () => new Promise(resolve => setImmediate(resolve))

test('new server revision warns about retained local edits without replacing them',async()=>{
  const local={...page(),backendId:1,backendStore:'cms-v1',draftRevision:1}
  local.cmsBaseline=cmsFingerprint(local)
  local.title='Local edits'
  const remote=response({title:'Server version',slug:'draft',parent:null,seo_title:'',seo_description:'',content:{schemaVersion:2,blocks:[]}},2)
  const state=setup({getPages:async()=>[remote]},[local])
  assert.equal(await state.loadPagesFromBackend(),true)
  assert.equal(state.pages.value[0].title,'Local edits')
  assert.equal(state.pages.value[0].draftRevision,1)
  assert.equal(state.pages.value[0].cmsConflict,true)
})

test('server deletion removes only clean cached CMS pages, retaining local recovery data',async()=>{
  const clean={...page(),id:'clean',backendStore:'cms-v1',backendId:10}
  clean.cmsBaseline=cmsFingerprint(clean)
  const edited={...clean,id:'edited',backendId:11,title:'Unsaved local text'}
  const local={...page(),id:'never-saved'}
  const state=setup({getPages:async()=>[]},[clean,edited,local])
  assert.equal(await state.loadPagesFromBackend(),true)
  assert.deepEqual(state.pages.value.map(p=>p.id),['edited','never-saved'])
})

test('JSONB object key order does not make a clean document dirty',()=>{
  const a={...page(),blocks:[{id:'text',type:'text',name:'Text',settings:{title:'A',description:'B'}}]}
  const b={...page(),blocks:[{id:'text',type:'text',name:'Text',settings:{description:'B',title:'A'}}]}
  assert.equal(cmsFingerprint(a),cmsFingerprint(b))
})

test('CMS save journals before sending, freezes data and keeps later edits',async()=>{
  let resolve, sent, durable=0
  const state=setup({createPage:payload=>{sent=payload; assert.ok(durable); return new Promise(r=>{resolve=r})}},undefined,async()=>{durable++;return true})
  const saving=state.savePageToBackend('local')
  await tick()
  assert.equal(state.pages.value[0].cmsPending.payload.operation_id,sent.operation_id)
  state.pages.value[0].title='Later'
  resolve(response(sent))
  await saving
  assert.equal(state.pages.value[0].title,'Later')
  assert.notEqual(cmsFingerprint(state.pages.value[0]),state.pages.value[0].cmsBaseline)
  assert.equal(state.saveStates.value.local.status,'pending')
})

test('uncertain creation survives reload and repeats exact operation',async()=>{
  let sent
  const state=setup({createPage:async p=>{sent=p;throw new TypeError('network')}})
  await assert.rejects(state.savePageToBackend('local'))
  const restored=JSON.parse(JSON.stringify(state.pages.value))
  assert.equal(state.saveStates.value.local.status,'verifying')
  restored[0].title='New edits'
  const resumed=setup({createPage:async p=>{assert.deepEqual(p,sent);return response(p)}},restored)
  await resumed.savePageToBackend('local')
  assert.equal(resumed.pages.value[0].title,'New edits')
  assert.equal(resumed.pages.value[0].cmsPending,undefined)
})

test('local journal failure prevents network request',async()=>{
  let calls=0
  const state=setup({createPage:async()=>{calls++}},undefined,async()=>false)
  await assert.rejects(state.savePageToBackend('local'),/локально/)
  assert.equal(calls,0)
})

test('revision conflict never rebases or discards local work',async()=>{
  const p={...page(),backendId:1,backendStore:'cms-v1',draftRevision:2}
  const state=setup({updatePage:async()=>{throw Object.assign(new Error('Conflict'),{status:409,code:'revision_conflict'})}},[p])
  await assert.rejects(state.savePageToBackend('local'))
  assert.equal(state.pages.value[0].draftRevision,2)
  assert.equal(state.pages.value[0].cmsConflict,true)
  assert.equal(state.pages.value[0].title,'Draft')
  await assert.rejects(state.savePageToBackend('local'),/конфликт/)
})

test('publish stops when editing continues during save',async()=>{
  let complete,sent,publishes=0
  const state=setup({createPage:p=>{sent=p;return new Promise(r=>{complete=r})},publishPage:async()=>{publishes++}})
  const publishing=state.publishPageInBackend('local')
  await tick()
  state.pages.value[0].title='New work'
  complete(response(sent))
  await assert.rejects(publishing,/новые правки/)
  assert.equal(publishes,0)
})

test('publication uses saved revision and expected version',async()=>{
  let request
  const state=setup({createPage:async p=>response(p),publishPage:async(id,p)=>{
    request=p; return {...response({title:'Draft',slug:'draft',content:{schemaVersion:2,blocks:[]}}),publication:{version:1,is_active:true}}
  }})
  await state.publishPageInBackend('local')
  assert.equal(request.expected_revision,1)
  assert.equal(request.expected_publication_version,0)
  assert.equal(state.pages.value[0].publication.is_active,true)
})

test('pending publication replay does not publish twice',async()=>{
  let calls=0
  const p={...page(),backendId:1,backendStore:'cms-v1',draftRevision:1}
  p.cmsPending={owner:'7',action:'publish',backendId:1,payload:{operation_id:'fixed',expected_revision:1,expected_publication_version:0},fingerprint:cmsFingerprint(p),createdAt:Date.now()}
  const state=setup({publishPage:async()=>{calls++;return {...response({title:'Draft',slug:'draft',content:{schemaVersion:2,blocks:[]}}),publication:{version:1,is_active:true}}}},[p])
  await state.publishPageInBackend('local')
  assert.equal(calls,1)
})

test('expired authentication preserves the unresolved operation for later recovery',async()=>{
  const pending={owner:'7',action:'create',payload:{operation_id:'exact'},fingerprint:'old',createdAt:Date.now()}
  const state=setup({getSession:async()=>{throw Object.assign(new Error('Login required'),{status:403})}},[{...page(),cmsPending:pending}])
  await assert.rejects(state.savePageToBackend('local'))
  assert.equal(state.pages.value[0].cmsPending.payload.operation_id,'exact')
})

test('remote merge matches identity, never equal slugs',async()=>{
  const remote=response({title:'Server',slug:'draft',content:{schemaVersion:2,blocks:[]}})
  const state=setup({getPages:async()=>[remote]})
  await state.loadPagesFromBackend()
  assert.equal(state.pages.value.length,2)
  assert.equal(state.pages.value[0].title,'Draft')
})

test('home assignment journals saved revision and site structure version',async()=>{
  let request
  const state=setup({createPage:async p=>({...response(p),site:{home_page_id:null,structure_version:4}}),getPages:async()=>[],
    setHomePage:async(id,p)=>{request=p;return {...response({title:'Draft',slug:'draft',content:{schemaVersion:2,blocks:[]}}),
      site:{home_page_id:1,structure_version:5},publication:{version:1,is_active:true,path:'/'}}}})
  await state.setHomePageInBackend('local')
  assert.equal(request.expected_revision,1)
  assert.equal(request.expected_structure_version,4)
  assert.equal(state.pages.value[0].publication.path,'/')
})


for (const action of ['publish', 'unpublish', 'setHome']) {
  test(`draft save never retries a pending ${action} operation`, async () => {
    const pending = {action, owner:'7', createdAt:Date.now(), payload:{operation_id:'pending-operation'}}
    const initial = {...page(), cmsPending:pending}
    let requests = 0
    const unexpected = async () => { requests++; throw new Error('Unexpected request') }
    const state = setup({getSession:unexpected, publishPage:unexpected, unpublishPage:unexpected,
      setHomePage:unexpected, createPage:unexpected, updatePage:unexpected}, [initial])
    await assert.rejects(state.savePageToBackend('local'), /сохранение черновика не повторяет публикацию/)
    assert.equal(requests, 0)
    assert.deepEqual(state.pages.value[0].cmsPending, pending)
  })
}
