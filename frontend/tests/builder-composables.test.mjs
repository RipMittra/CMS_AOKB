import test from 'node:test'
import assert from 'node:assert/strict'
import { createRenderer, h, markRaw, nextTick, ref, shallowRef, computed, effectScope } from 'vue'
import { useBuilderPreview } from '../app/components/builder/composables/useBuilderPreview.js'
import { useBuilderSelection } from '../app/components/builder/composables/useBuilderSelection.js'
import { useBuilderShortcuts } from '../app/components/builder/composables/useBuilderShortcuts.js'
import { usePageImportExport } from '../app/components/builder/composables/usePageImportExport.js'
import { writeDocument } from '../app/shared/pageDocument.js'

const origin = 'https://cms.example.invalid'
const heading = id => ({ id, type:'heading', settings:{ text:id, level:'h2' } })
const channel = 'aokb-builder-preview'

// Real Vue lifecycle hooks, without a browser or Nuxt server.
function mount(setup) {
  const renderer = createRenderer({
    createElement: () => ({}), createText: () => ({}), createComment: () => ({}),
    insert() {}, remove() {}, setText() {}, setElementText() {}, patchProp() {},
    parentNode: () => null, nextSibling: () => null,
  })
  const app = renderer.createApp({ setup() { setup(); return () => h('div') } })
  app.mount({})
  return app
}
function browser(t) {
  const listeners = new Map()
  const previous = globalThis.window
  globalThis.window = {
    location:{ origin },
    addEventListener(type, handler) {
      if (!listeners.has(type)) listeners.set(type,new Set())
      listeners.get(type).add(handler)
    },
    removeEventListener(type, handler) { listeners.get(type)?.delete(handler) },
  }
  t.after(() => { if(previous === undefined) delete globalThis.window; else globalThis.window = previous })
  return { listeners, emit(type,event) { for(const fn of listeners.get(type) ?? []) fn(event) } }
}
function replaceGlobal(t, name, value) {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis,name)
  Object.defineProperty(globalThis,name,{value,configurable:true,writable:true})
  t.after(() => { if(descriptor) Object.defineProperty(globalThis,name,descriptor); else delete globalThis[name] })
}

test('preview: state, origin/source/channel guards, selection, scroll and lifecycle', async t => {
  const {listeners,emit} = browser(t)
  const messages=[]
  const frame=markRaw({postMessage:(data,target)=>messages.push({data,target})})
  const host=markRaw({})
  let resize, observed, disconnected=0, opened=0, preview
  replaceGlobal(t,'ResizeObserver',class {
    constructor(callback){resize=callback}
    observe(element){observed=element}
    disconnect(){disconnected++}
  })
  const blocks=ref([heading('a'),{...heading('hidden'),hidden:true},heading('b')])
  let selectedId,catalogView,activeTextField
  const app=mount(()=>{
    const selection=useBuilderSelection({blocks,currentPageId:ref('page'),storageReady:ref(true),travelHistory:()=>{}})
    ;({selectedId,catalogView,activeTextField}=selection)
    catalogView.value={entry:'entry'};activeTextField.value={}
    preview=useBuilderPreview({blocks,selectedId,catalogView,onSelectBlock:selection.selectBlock,openBlockPalette:()=>opened++})
    preview.previewFrame.value=markRaw({contentWindow:frame})
    preview.canvasHost.value=host
  })
  try {
    await nextTick()
    assert.equal(observed,host)
    assert.equal(preview.previewUrl,'/builder-preview')
    assert.equal(preview.previewWidth.value,'1440px')
    assert.equal(preview.previewScale.value,800/1440)
    resize([{contentRect:{width:720}}]);assert.equal(preview.previewScale.value,0.5)
    preview.deviceMode.value='mobile';assert.equal(preview.previewWidth.value,'375px');assert.equal(preview.previewScale.value,1)
    preview.deviceMode.value='desktop';preview.scaleMode.value='actual';assert.equal(preview.previewScale.value,1)
    const message=(type,extra={})=>({origin,source:frame,data:{channel,type,...extra}})
    emit('message',message('ready'))
    assert.deepEqual(messages.at(-1),{target:origin,data:{channel,type:'state',blocks:[heading('a'),heading('b')],selectedId:'a',catalogView:{entry:'entry'},cleanPreview:false}})
    emit('message',{...message('select',{id:'b'}),origin:'https://other.invalid'})
    emit('message',{...message('select',{id:'b'}),source:{}})
    emit('message',{...message('select',{id:'b'}),data:{channel:'other',type:'select',id:'b'}})
    emit('message',message('select',{id:'hidden'}))
    emit('message',message('select',{id:'missing'}))
    assert.equal(selectedId.value,'a');assert.ok(activeTextField.value);assert.ok(catalogView.value)
    emit('message',message('select',{id:'b'}))
    assert.equal(selectedId.value,'b');assert.equal(activeTextField.value,null);assert.equal(catalogView.value,null)
    preview.cleanPreview.value=true;await nextTick()
    assert.equal(messages.at(-1).data.cleanPreview,true);assert.equal(messages.at(-1).data.selectedId,'b')
    blocks.value[0].settings.text='updated';await nextTick();assert.equal(messages.at(-1).data.blocks[0].settings.text,'updated')
    preview.scrollToSelectedBlock();assert.deepEqual(messages.at(-1),{target:origin,data:{channel,type:'scroll-to',id:'b'}})
    emit('message',message('open-palette'));assert.equal(opened,1)
    assert.equal(listeners.get('message').size,1)
  } finally {app.unmount()}
  assert.equal(listeners.get('message').size,0);assert.equal(disconnected,1)
})

test('shortcuts: undo, redo, palette and existing keyboard guards; remove handlers on unmount', t => {
  const {listeners,emit}=browser(t)
  const editing=ref(true),cleanPreview=ref(false),page=ref({id:'a'}),canUndo=ref(true),canRedo=ref(true)
  const history=[];let opened=0
  const app=mount(()=>useBuilderShortcuts({editing,cleanPreview,page,canUndo,canRedo,restoreHistory:d=>history.push(d),openBlockPalette:()=>opened++}))
  const key=(value,options={})=>{
    const event={key:value,defaultPrevented:false,preventDefault(){this.defaultPrevented=true},...options}
    emit('keydown',event);return event.defaultPrevented
  }
  try {
    assert.equal(listeners.get('keydown').size,2)
    assert.equal(key('z',{ctrlKey:true}),true);assert.equal(key('Z',{metaKey:true,shiftKey:true}),true);assert.equal(key('y',{ctrlKey:true}),true)
    assert.deepEqual(history,[-1,1,1]);assert.equal(key('z'),false);assert.equal(key('z',{ctrlKey:true,altKey:true}),false)
    assert.equal(key('z',{ctrlKey:true,target:{closest:()=>true}}),false)
    canUndo.value=false;assert.equal(key('z',{ctrlKey:true}),false);canRedo.value=false;assert.equal(key('y',{ctrlKey:true}),false)
    assert.equal(key('/'),true);assert.equal(opened,1)
    for (const options of [{ctrlKey:true},{metaKey:true},{altKey:true},{isComposing:true},{target:{closest:()=>true}}])assert.equal(key('/',options),false)
    key('/',{defaultPrevented:true});assert.equal(opened,1)
    editing.value=false;assert.equal(key('/'),false);editing.value=true
    cleanPreview.value=true;assert.equal(key('/'),false);assert.equal(key('z',{ctrlKey:true}),false);cleanPreview.value=false
    page.value=null;assert.equal(key('/'),false);assert.equal(opened,1)
  } finally {app.unmount()}
  assert.equal(listeners.get('keydown').size,0)
  assert.equal(key('/'),false)
})

function importHarness(t) {
  const currentPageId=ref('a'),page=ref({id:'a',title:'Тестовая страница',parent:null,seoTitle:'SEO'})
  const data=ref([heading('original')]),selectedId=ref('original'),structureError=ref(''),notice=ref('')
  let commits=0,failCommit=false
  const blocks=computed({get:()=>data.value,set:next=>{if(failCommit)throw new Error('Дерево отклонено');commits++;data.value=next}})
  const runCommand=action=>{try {const result=action();structureError.value='';return result}catch(error){structureError.value=error.message}}
  const readers=[]
  replaceGlobal(t,'FileReader',class {constructor(){readers.push(this)}readAsText(file,encoding){this.file=file;this.encoding=encoding}})
  const scope=effectScope();t.after(()=>scope.stop())
  const io=scope.run(()=>usePageImportExport({page,blocks,currentPageId,selectedId,structureError,notice,runCommand}))
  function read(text){const input={files:[{name:'page.json'}],value:'chosen'};io.importPage({target:input});const reader=readers.at(-1);assert.equal(reader.encoding,'UTF-8');return{input,reader,finish(){reader.result=text;reader.onload()}}}
  return {io,page,currentPageId,data,selectedId,structureError,notice,read,commits:()=>commits,fail:()=>failCommit=true}
}

test('import: valid document staged until confirmation, replaces only blocks via controller setter', t => {
  const a=importHarness(t)
  const incoming=writeDocument([heading('new')])
  const request=a.read(JSON.stringify({...incoming,title:'Другое название',id:'other'}));request.finish()
  assert.equal(request.input.value,'');assert.equal(a.io.pendingImport.value.pageId,'a');assert.equal(a.commits(),0)
  assert.equal(a.data.value[0].id,'original');assert.equal(a.page.value.title,'Тестовая страница')
  a.io.confirmImport();assert.equal(a.commits(),1);assert.equal(a.data.value[0].id,'new');assert.equal(a.selectedId.value,null);assert.match(a.notice.value,/можно отменить/);assert.equal(a.io.pendingImport.value,null)
})

test('import: invalid JSON, file errors, page changes during reading and before confirmation', async t => {
  const a=importHarness(t)
  const malformed=a.read('{');malformed.finish();assert.match(a.structureError.value,/Ошибка импорта/);assert.equal(malformed.input.value,'');assert.equal(a.io.pendingImport.value,null)
  const failed=a.read('');failed.reader.onerror();assert.equal(failed.input.value,'');assert.match(a.structureError.value,/Не удалось прочитать/)
  const valid=JSON.stringify(writeDocument([heading('new')]))
  const delayed=a.read(valid);a.currentPageId.value='b';await nextTick();delayed.finish();assert.match(a.structureError.value,/Страница изменилась/);assert.equal(a.io.pendingImport.value,null)
  const pending=a.read(valid);pending.finish();assert.equal(a.io.pendingImport.value.pageId,'b');a.currentPageId.value='c';a.io.confirmImport();assert.match(a.structureError.value,/Выбранная страница изменилась/);assert.equal(a.commits(),0)
  const staged=a.read(valid);staged.finish();a.currentPageId.value='d';await nextTick();assert.equal(a.io.pendingImport.value,null);assert.equal(a.commits(),0)
  const rejected=a.read(valid);rejected.finish();a.fail();a.io.confirmImport();assert.equal(a.structureError.value,'Дерево отклонено');assert.equal(a.selectedId.value,'original');assert.equal(a.io.pendingImport.value,null);assert.equal(a.commits(),0)
})

test('export: JSON content, metadata, filename and object URL cleanup', async t => {
  const a=importHarness(t)
  let blob, clicked=0, removed=0, appended=0, revoked, scheduled
  const link={click(){clicked++},remove(){removed++}}
  replaceGlobal(t,'document',{createElement:tag=>{assert.equal(tag,'a');return link},body:{appendChild(node){assert.equal(node,link);appended++}}})
  t.mock.method(URL,'createObjectURL',value=>{blob=value;return 'blob:test'})
  t.mock.method(URL,'revokeObjectURL',value=>{revoked=value})
  t.mock.method(globalThis,'setTimeout',(fn,delay)=>{assert.equal(delay,1000);scheduled=fn})
  a.io.exportPage()
  assert.equal(link.href,'blob:test');assert.equal(link.download,'тестовая-страница.json');assert.equal(clicked,1);assert.equal(removed,1);assert.equal(appended,1)
  assert.equal(blob.type,'application/json;charset=utf-8');const exported=JSON.parse(await blob.text())
  assert.deepEqual(exported,{...writeDocument(a.data.value),id:'a',title:'Тестовая страница',slug:'a',parent:null,seoTitle:'SEO',seoDescription:'',exportedAt:exported.exportedAt})
  assert.ok(Number.isFinite(Date.parse(exported.exportedAt)));scheduled();assert.equal(revoked,'blob:test')
  a.page.value=null;a.io.exportPage();assert.match(a.structureError.value,/Сначала выберите страницу/);assert.equal(clicked,1)
})

function selectionHarness(t, initial, travelHistory=()=>{}) {
  const blocks=ref(initial),currentPageId=ref('a'),storageReady=ref(true)
  const scope=effectScope();t.after(()=>scope.stop())
  const selection=scope.run(()=>useBuilderSelection({blocks,currentPageId,storageReady,travelHistory:(direction)=>travelHistory(direction,blocks)}))
  return {blocks,currentPageId,storageReady,selection,scope}
}

test('selection: one editor selection for tree and preview, path and inherited locks', async t => {
  const {blocks,selection:s}=selectionHarness(t,[{id:'container',type:'container',settings:{title:'Контейнер'},children:[heading('a'),heading('b'),{...heading('c'),locked:true}]}])
  assert.equal(s.selectedId.value,'container')
  s.catalogView.value={entry:'entry'};s.activeTextField.value={}
  s.selectBlock('b')
  assert.equal(s.selectedBlock.value.id,'b');assert.equal(s.catalogView.value,null);assert.equal(s.activeTextField.value,null)
  assert.deepEqual(s.selectionPath.value.map(x=>x.id),['container','b'])
  assert.equal(s.canMoveSelected(-1),true);assert.equal(s.canMoveSelected(1),false)
  assert.equal(s.selectionLocked.value,false)
  blocks.value[0].locked=true
  await nextTick();assert.equal(s.lockSource.value.id,'container');assert.equal(s.selectionLocked.value,true);assert.equal(s.canMoveSelected(-1),false)
  blocks.value[0].locked=false;s.selectBlock('c');assert.equal(s.lockSource.value.id,'c');assert.equal(s.canMoveSelected(-1),false)
  s.selectBlock('missing');assert.equal(s.selectedBlock.value,null);s.clearMissingSelection();assert.equal(s.selectedId.value,null)
})

test('selection: page changes and storage readiness retain first-block policy and clear catalog context', async t => {
  const {blocks,currentPageId,storageReady,selection:s}=selectionHarness(t,[heading('a'),heading('b')])
  s.selectBlock('b');await nextTick();s.catalogView.value={entry:'old'};s.activeTextField.value={}
  currentPageId.value='other';blocks.value=[heading('new'),heading('another')]
  await nextTick();assert.equal(s.selectedId.value,'new');assert.equal(s.catalogView.value,null);assert.equal(s.activeTextField.value,null)
  storageReady.value=false;blocks.value=[];await nextTick();assert.equal(s.selectedId.value,null)
  storageReady.value=true;blocks.value=[heading('restored')];await nextTick();assert.equal(s.selectedId.value,'restored')
})

test('selection: history keeps surviving IDs and clears removed IDs; focus does not modify the document', async t => {
  const directions=[]
  const {blocks,selection:s,scope}=selectionHarness(t,[heading('a'),heading('b')],(direction,rows)=>{
    directions.push(direction);rows.value=direction===-1?[heading('a'),heading('b')]:[heading('a')]
  })
  s.selectBlock('b');await nextTick()
  const field={contains:target=>target==='inside'};s.activeTextField.value=field;s.onSettingsFocus({target:'inside'});assert.equal(s.activeTextField.value,field)
  s.onSettingsFocus({target:'outside'});assert.equal(s.activeTextField.value,null)
  s.activeTextField.value=field;s.restoreHistory(-1);assert.equal(s.selectedId.value,'b');assert.equal(s.activeTextField.value,null)
  s.restoreHistory(1);assert.equal(s.selectedId.value,null);assert.deepEqual(directions,[-1,1]);assert.deepEqual(blocks.value,[heading('a')])
  s.selectBlock('a');scope.stop();blocks.value=[];await nextTick();assert.equal(s.selectedId.value,'a')
})
