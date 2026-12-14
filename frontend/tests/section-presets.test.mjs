import {test} from 'node:test'
import assert from 'node:assert/strict'
import {ref} from 'vue'
import {getPagePresets,createPresetBlocks,hasVisibleH1} from '../app/shared/pagePresets.js'
import {writeDocument,toEditorBlocks} from '../app/shared/pageDocument.js'
import {createDocumentController} from '../app/shared/documentController.js'
import {emailHref,filterContacts} from '../app/shared/contactDirectory.js'
import {readFile} from 'node:fs/promises'

test('Django API fixtures match the current browser preset generator',async()=>{
  const fixtures=JSON.parse(await readFile(new URL('../../backend/pages/fixtures/section-presets.json',import.meta.url),'utf8'))
  const current=getPagePresets().map(p=>{let n=0;return {id:p.id,document:writeDocument(createPresetBlocks(p.id,()=>`${p.id}-${++n}`))}})
  assert.deepEqual(fixtures,current)
})

test('section presets roundtrip through document v2 with independent identifiers',()=>{
  const ids=new Set()
  for(const preset of getPagePresets()){
    const a=createPresetBlocks(preset.id),b=createPresetBlocks(preset.id)
    for(const block of [...a,...b]){
      assert.ok(!ids.has(block.id));ids.add(block.id)
      for(const item of block.type==='infoTiles'?block.settings.items:[]){assert.ok(!ids.has(item.id));ids.add(item.id)}
    }
    const doc=writeDocument(a)
    assert.deepEqual(writeDocument(toEditorBlocks(doc)),doc)
    a[0].name='Changed';assert.notEqual(b[0].name,'Changed')
    for(const block of b)if(block.type==='contactDirectory')assert.equal(block.settings.siteContacts,false)
  }
})

test('appending a complete preset preserves existing blocks and undo restores them',()=>{
  const original=[{id:'old',type:'text',name:'Existing',settings:{description:'Keep'}}]
  const pages=ref([{id:'p',title:'Page',blocks:structuredClone(original)}])
  const controller=createDocumentController({pages,currentPageId:ref('p'),createBlock(){},createId:()=>crypto.randomUUID()})
  controller.commit([...original,...createPresetBlocks('departments')],'p')
  assert.equal(pages.value[0].blocks[0].settings.description,'Keep')
  controller.travel(-1,'p')
  assert.deepEqual(JSON.parse(JSON.stringify(pages.value[0].blocks)),original)
})

test('current shelf includes service compositions; historical factories remain available',()=>{
  assert.deepEqual(getPagePresets().map(p=>p.id),['editorialArticle','photoGroup','centers','departments','department','contacts','servicesOverview','servicePage','paidServices'])
  for(const id of ['patients','patientGuide'])assert.ok(writeDocument(createPresetBlocks(id)).blocks.length)
})

test('presets provide one H1 and avoid adding another to existing content',()=>{
  for(const {id,kind} of getPagePresets()){
    assert.equal(createPresetBlocks(id).filter(b=>b.type==='heading' && b.settings.level==='h1').length,kind==='fragment'?0:1)
    const existing=[{type:'section',children:[{type:'heading',settings:{level:'h1'}}]}]
    const added=createPresetBlocks(id,undefined,existing)
    assert.equal(added.filter(b=>b.type==='heading' && b.settings.level==='h1').length,0)
    assert.equal(existing[0].children[0].settings.level,'h1')
  }
})

test('H1 detection follows visible blocks and visible ancestors, including banner and hero',()=>{
  for(const block of [{type:'heading',settings:{level:'h1'}},{type:'hero',settings:{title:'Title'}},
    {type:'hero',data:{slides:[{title:''},{title:'Next'}]}},{type:'demoBanner'}]){
    assert.equal(hasVisibleH1([block]),true)
    assert.equal(hasVisibleH1([{...block,hidden:true}]),false)
    assert.equal(hasVisibleH1([{type:'container',hidden:true,children:[block]}]),false)
    assert.equal(hasVisibleH1([{type:'container',children:[block]}]),true)
    assert.equal(createPresetBlocks('department',undefined,[{...block,hidden:true}])[0].settings.level,'h1')
    assert.equal(createPresetBlocks('department',undefined,[block])[0].settings.level,'h2')
  }
  assert.equal(hasVisibleH1([{type:'hero',settings:{title:'Old',slides:[]}}]),false)
  assert.equal(hasVisibleH1([{type:'hero',settings:{slides:[{title:''}]}}]),false)
  assert.equal(hasVisibleH1([{type:'text',settings:{descriptionHtml:'<h1>Rich title</h1>'}}]),true)
  assert.equal(hasVisibleH1([{type:'text',settings:{description:'<h1>Escaped plain text</h1>'}}]),false)
  assert.equal(hasVisibleH1([{type:'text',hidden:true,settings:{descriptionHtml:'<h1>Hidden</h1>'}}]),false)
})

test('contact search supports name, email and formatted phone without mutating data',()=>{
  const entries=[{name:'Регистратура',phone:'+7 (4162) 123-456',email:'info@example.org'},
    {name:'Приёмная',phone:'+7 (4162) 987-654',email:'office@example.org'}]
  assert.deepEqual(filterContacts(entries,'РЕГИСТР'),[entries[0]])
  assert.deepEqual(filterContacts(entries,'4162123'),[entries[0]])
  assert.deepEqual(filterContacts(entries,'OFFICE'),[entries[1]])
  assert.equal(filterContacts(entries,'не существует').length,0)
  assert.equal(entries.length,2)
})

test('email links reject URL schemes, whitespace and header injection',()=>{
  assert.equal(emailHref('info@example.org'),'mailto:info@example.org')
  for(const bad of ['javascript:alert(1)','a@example.org\r\nBcc:x@y.org','a b@example.org','mailto:a@example.org'])assert.equal(emailHref(bad),undefined)
})
