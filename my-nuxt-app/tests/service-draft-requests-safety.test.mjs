import test from 'node:test'
import assert from 'node:assert/strict'
import {serviceDraftRequest} from '../app/shared/serviceDraftRequests.js'
const id='40000000-0000-4000-8000-000000000001'
test('draft requests isolate data and never target public or publishing endpoints',()=>{
  const draft={title:'Услуга',content:{schemaVersion:2,blocks:[]}}
  let n=0
  const create=serviceDraftRequest(null,null,draft,()=>String(++n))
  const before=JSON.stringify(create)
  draft.title='Другой текст';draft.content.blocks.push({id:'local'})
  assert.equal(JSON.stringify(create),before)
  assert.equal(create.endpoint,'/cms/services/');assert.equal(create.method,'POST')
  assert.notEqual(create.body.operation_id,create.body.client_id)
  const update=serviceDraftRequest(id,2,{title:'Услуга'},()=>id)
  assert.equal(update.endpoint,`/cms/services/${id}/`)
  assert.equal(update.body.expected_revision,2)
  assert.ok(!JSON.stringify(update).includes('/publish/'))
})
test('unsafe identifiers and invalid revisions cannot build update requests',()=>{
  for(const key of ['../pages/1','https://evil.example/','//evil.example/',id+'/publish'])assert.throws(()=>serviceDraftRequest(key,1,{title:'Услуга'}))
  for(const revision of [true,0,-1,'1',Number.MAX_SAFE_INTEGER+1])assert.throws(()=>serviceDraftRequest(id,revision,{title:'Услуга'}))
  assert.throws(()=>serviceDraftRequest(null,null,{title:' '}))
})
