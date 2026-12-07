import test from 'node:test'
import assert from 'node:assert/strict'
import {validSectionFields} from '../app/shared/sectionFields.js'
import {contactMethods,contactMethodHref,siteContactPresentation,filterContacts} from '../app/shared/contactDirectory.js'

test('new contact fields enforce bounds and types',()=>{
  const valid={methods:[{kind:'phone',label:'Запись',value:'+74162123456'}],inFooter:false,purpose:'Запись на приём'}
  assert.ok(validSectionFields('contactDirectory',{entries:[valid]}))
  for(const patch of [{inFooter:'false'},{purpose:'x'.repeat(501)},{methods:{}},{methods:Array(21).fill(valid.methods[0])},{methods:[{kind:'url',label:'',value:'javascript:alert(1)'}]},{methods:[{kind:'email',label:'',value:'x'.repeat(255)}]}]) {
    assert.equal(validSectionFields('contactDirectory',{entries:[{...valid,...patch}]}),false)
  }
})
test('methods cannot create unsafe links; legacy values stay readable without mutation',()=>{
  for(const method of [{kind:'phone',value:'javascript:alert(1)'},{kind:'email',value:'mail@example.org\r\nBcc: other@example.org'},{kind:'url',value:'https://example.org'}])assert.equal(contactMethodHref(method),undefined)
  const legacy={name:'Контакт',phone:'+74162123456',email:'mail@example.org',inHeader:true}
  const before=structuredClone(legacy)
  assert.equal(contactMethods(legacy).length,2)
  assert.deepEqual(legacy,before)
  const edited={...legacy,methods:[{kind:'phone',label:'Приёмная',value:'+74162654321'}],inFooter:false}
  assert.equal(filterContacts([edited],'123456').length,0)
  const result=siteContactPresentation([{type:'contactDirectory',settings:{siteContacts:true,entries:[edited]}}])
  assert.equal(result.contacts[0].phoneLink,'+74162654321')
  assert.equal(result.contacts[0].inFooter,false)
  assert.equal(result.header.length,1)
})
