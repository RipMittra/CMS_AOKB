import test from 'node:test'
import assert from 'node:assert/strict'
import {contactExtraLink} from '../app/shared/contactDirectory.js'
import {validSectionFields} from '../app/shared/sectionFields.js'

test('links are opt-in and disabling does not modify saved values',()=>{
  const entry={linkText:'Как добраться',linkUrl:'/contacts/?tab=test',showLink:false}
  const before=structuredClone(entry)
  assert.equal(contactExtraLink(entry),null)
  assert.deepEqual(entry,before)
  assert.equal(contactExtraLink({...entry,showLink:undefined}),null)
  assert.deepEqual(contactExtraLink({...entry,showLink:true}),{text:entry.linkText,href:entry.linkUrl})
})
test('unsafe destinations and missing labels never render links',()=>{
  for(const linkUrl of ['javascript:alert(1)','data:text/html,test','//evil.example','/\\evil.example','https://user:pass@example.org','https://example.org\nInjected: x']) {
    assert.equal(contactExtraLink({showLink:true,linkText:'Перейти',linkUrl}),null)
  }
  assert.equal(contactExtraLink({showLink:true,linkText:' ',linkUrl:'/contacts/'}),null)
  assert.equal(contactExtraLink({showLink:true,linkText:'Перейти',linkUrl:''}),null)
  assert.ok(contactExtraLink({showLink:true,linkText:'Контакт',linkUrl:'/contacts/#contact-a--b'}))
})
test('optional fields enforce boolean and size limits without invalidating old records',()=>{
  const valid=entry=>validSectionFields('contactDirectory',{entries:[entry]})
  assert.equal(valid({}),true)
  assert.equal(valid({showLink:false,linkText:'Проезд',linkUrl:'/contacts/'}),true)
  for(const entry of [{showLink:'true'},{showLink:1},{linkText:'x'.repeat(201)},{linkUrl:'x'.repeat(2049)},{linkUrl:[]},{linkText:null}])assert.equal(valid(entry),false)
})
