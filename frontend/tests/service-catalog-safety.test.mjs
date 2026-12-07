import test from 'node:test'
import assert from 'node:assert/strict'
import {readDocument} from '../app/shared/pageDocument.js'
const block=(id,settings={})=>({id,type:'serviceCatalog',settings})
test('catalog documents cannot select drafts, untyped flags, nested or duplicate sources',()=>{
  for(const blocks of [[block('a',{source:'draft_services'})],[block('a',{searchable:'true'})],[block('a'),block('b')],
    [{id:'parent',type:'section',settings:{},children:[block('a')]}]])assert.throws(()=>readDocument({schemaVersion:1,blocks}))
  const document={schemaVersion:1,blocks:[block('a',{source:'published_services',searchable:true,showCategories:true})]}
  const before=structuredClone(document);readDocument(document);assert.deepEqual(document,before)
})
