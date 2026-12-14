import test from 'node:test'
import assert from 'node:assert/strict'
import {contactAnchor} from '../app/shared/contactDirectory.js'
import {tabQueryKey, contactFromHash, panelForContact, resolveContentPanel, contactTabSelections} from '../app/shared/contentNavigation.js'

const directory = {id:'directory',type:'contactDirectory',settings:{entries:[{id:'entry',name:'Контакт'}]}}
const panels = [
  {id:'first',type:'section',children:[]},
  {id:'second',type:'section',children:[{id:'nested',type:'tabs',children:[
    {id:'inner',type:'section',children:[directory]},
  ]}]},
  {id:'hidden',type:'section',hidden:true,children:[{...directory,id:'secret'}]},
]
const hash = '#'+contactAnchor('directory','entry')

test('URL values are matched only against visible IDs and never coerced', () => {
  for (const value of ['hidden','__proto__','<script>alert(1)</script>', ['second'], {}, null]) {
    assert.equal(resolveContentPanel(panels,value,'#unknown').id,'first')
  }
  assert.equal(panelForContact(panels,'#'+contactAnchor('secret','entry')),null)
  const hiddenAncestor = [{id:'outer',hidden:true,children:[directory]}]
  assert.equal(panelForContact(hiddenAncestor,hash),null)
  assert.deepEqual(contactTabSelections([{id:'tabs',type:'tabs',children:hiddenAncestor}],hash),{})
})

test('fragments must exactly match an existing contact and cannot act as selectors or URLs', () => {
  for (const fragment of ['javascript:alert(1)','#contact-\"] img','#contact-%ZZ',hash+'-extra',hash.toUpperCase(),[hash]]) {
    assert.equal(contactFromHash('directory',directory.settings.entries,fragment),null)
    assert.equal(panelForContact(panels,fragment),null)
  }
  assert.equal(contactFromHash('other-directory',directory.settings.entries,hash),null)
})

test('untrusted block IDs have collision-free query keys without prototype keys', () => {
  const ids=['__proto__','constructor','a/b','a?b','a-b','a b','Центры','😀']
  const keys=ids.map(tabQueryKey)
  assert.equal(new Set(keys).size,ids.length)
  assert.ok(keys.every(key=>/^tab_[0-9a-f-]+$/.test(key)))
})

test('resolving deep links does not modify or unhide page content', () => {
  const blocks=[{id:'outer',type:'tabs',children:panels}]
  const before=structuredClone(blocks)
  assert.equal(resolveContentPanel(panels,'hidden',hash).id,'second')
  assert.deepEqual(contactTabSelections(blocks,hash),{
    [tabQueryKey('outer')]:'second', [tabQueryKey('nested')]:'inner',
  })
  assert.deepEqual(blocks,before)
})


test('selected contacts open nested tabs through their published source anchor, not stale local bindings', () => {
  const selected = {id:'selection',type:'contactDirectory',settings:{contactMode:'selected',sourceBlockId:'main',selectedContactIds:['b','a'],entries:[]}}
  const tree = [{id:'tabs',type:'tabs',children:[{id:'empty',type:'section',children:[]},{id:'contacts',type:'section',children:[selected]}]}]
  const sourceHash='#'+contactAnchor('main','a')
  assert.equal(panelForContact(tree[0].children,sourceHash).id,'contacts')
  assert.deepEqual(contactTabSelections(tree,sourceHash),{[tabQueryKey('tabs')]:'contacts'})
  assert.equal(panelForContact(tree[0].children,'#'+contactAnchor('main','missing')),null)
  selected.hidden=true; assert.equal(panelForContact(tree[0].children,sourceHash),null)
  selected.hidden=false; selected.settings.contactMode='local'; assert.equal(panelForContact(tree[0].children,sourceHash),null)
  selected.settings.contactMode='selected'; selected.settings.siteContacts=true; assert.equal(panelForContact(tree[0].children,sourceHash),null)
})
