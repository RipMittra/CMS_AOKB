import test from 'node:test'
import assert from 'node:assert/strict'
import {contactLinkOptions} from '../app/shared/contactLinkOptions.js'
const directory=(id,entry={id:'entry',name:'Регистратура',address:'Адрес'})=>({id,type:'contactDirectory',settings:{entries:[entry]}})
test('only visible named contacts with persistent IDs are offered; content is not changed',()=>{
  const blocks=[directory('valid'),{...directory('hidden'),hidden:true},
    {type:'section',hidden:true,children:[directory('hidden-descendant')]},
    {type:'catalog',children:[directory('needs-catalog-route')]},directory('legacy',{name:'Без ID'}),directory('blank',{id:'blank',name:' '})]
  const before=structuredClone(blocks)
  const options=contactLinkOptions(blocks)
  assert.equal(options.length,1)
  assert.ok(options[0].url.startsWith('/contacts/#contact-'))
  assert.deepEqual(blocks,before)
})
test('IDs cannot inject selectors or redirect links to another origin',()=>{
  const options=contactLinkOptions([directory('//evil.example/#\"]',{id:'<script>',name:'<b>Контакт</b>'})])
  const url=new URL(options[0].url,'https://hospital.example')
  assert.equal(url.origin,'https://hospital.example')
  assert.equal(url.pathname,'/contacts/')
  assert.match(url.hash,/^#contact-[0-9a-f-]+$/)
  assert.equal(options[0].label,'<b>Контакт</b>') // Label is text, never HTML.
})
