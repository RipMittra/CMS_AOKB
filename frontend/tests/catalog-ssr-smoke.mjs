import { register,createRequire } from 'node:module'
import assert from 'node:assert/strict'
register('./composite-sfc-loader.mjs',import.meta.url)
const require=createRequire(import.meta.url)
const {createSSRApp,h,ref,computed,reactive,createRenderer,nextTick}=require('vue')
const {renderToString}=require('vue/server-renderer')
const route=reactive({path:'/centers/',query:{},hash:'#section-cat'})
const pushed=[]
globalThis.useRoute=()=>route
globalThis.useRouter=()=>({push:async next=>{pushed.push(next);route.query=next.query;route.hash=next.hash}})
const storage=new Map();globalThis.localStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,String(v)),removeItem:k=>storage.delete(k)}
const {getBlockEditor}=await import('../app/components/builder/settings/blockEditors.js')
const {getCompositeRenderer}=await import('../app/components/Blocks/composite/renderer.js')
const {getCatalogRenderer}=await import('../app/components/Blocks/catalog/renderer.js')
const {getBlockDefinition,blockRegistry}=await import('../app/components/rendering/blockRegistry.js')
const {getAvailableBlocks}=await import('../app/shared/blocks/palette.js')
const {getBlockContract}=await import('../app/shared/blocks/definitions.js')
const {createLayout}=await import('../app/shared/blocks/layouts.js')
for(const key of ['constructor','toString','__proto__','hasOwnProperty','unknown-block-type']) {
  assert.equal(getBlockEditor(key),null); assert.equal(getBlockDefinition(key),null); assert.equal(getCompositeRenderer(key),null); assert.equal(getCatalogRenderer(key),null)
}
const {catalogQueryKeys}=await import('../app/shared/blocks/navigationCatalog.js')
const {catalogContext,catalogAllowedChildren}=await import('../app/shared/blocks/catalogEditor.js')
const {findBlock,insertBlock}=await import('../app/shared/blocks/tree.js')
const RecursiveBlockNode=(await import('../app/components/rendering/RecursiveBlockNode.vue')).default
const BlockSettings=(await import('../app/components/builder/settings/BlockSettings.vue')).default
const CatalogSettings=(await import('../app/components/Blocks/catalog/CatalogSettings.vue')).default
const palette=getAvailableBlocks(true);assert.equal(palette.length,35);assert.equal(Object.keys(blockRegistry).length,24)
for(const {type} of palette){const contract=getBlockContract(type);const editor=getBlockEditor(type);assert.equal(editor.type,contract.editorKey);assert.ok(editor.component);const renderer=getCompositeRenderer(type)??getCatalogRenderer(type)??getBlockDefinition(type);assert.ok(renderer,type);if(contract.acceptsChildren)assert.equal(renderer.type,contract.rendererKey);else assert.ok(renderer.component,type)}
for(const type of ['catalog','catalogEntry','catalogDetail']){assert.equal(getBlockEditor(type).component,CatalogSettings);assert.equal(getCatalogRenderer(type).mode,type==='catalog'?'catalog':'grid')}
const heading=(id,text)=>({id,type:'heading',name:text,settings:{text,level:'h3'}})
const uuid='b95f78e8-fb47-4a56-bc72-4fdb2d45c511'
const d={...createLayout('catalogDetail','detail'),settings:{title:'Первое отделение',unitHours:'09:00–17:00',unitSummary:'Описание отделения',directoryId:uuid,directoryRevision:3,directoryPublishedRevision:2},children:[heading('dh','Подробности отделения')]}
const hidden={...createLayout('catalogDetail','hidden'),settings:{title:'Скрытое отделение'},hidden:true}
const e={...createLayout('catalogEntry','entry'),settings:{title:'Первый центр',unitSummary:'Краткие сведения'},children:[heading('eh','Описание центра'),d,hidden]}
const foreign={...createLayout('catalogEntry','foreign'),settings:{title:'Второй центр'},children:[{...createLayout('catalogDetail','foreign-detail'),settings:{title:'Чужое отделение'}}]}
const c={...createLayout('catalog','cat'),settings:{...createLayout('catalog','unused').settings,preset:'centers',title:'Центры',collectionLabel:'Отделения'},children:[e,foreign]}
const keys=catalogQueryKeys(c.id)
function ui(app){app.component('UIcon',{render:()=>h('span')});app.component('NuxtLink',{props:['to'],setup:(p,{slots})=>()=>h('a',{href:p.to},slots.default?.())});return app}
async function render(component,props,provided={}){const app=ui(createSSRApp({render:()=>h(component,props)}));for(const [k,v] of Object.entries(provided))app.provide(k,v);return renderToString(app)}
const renderCatalog=(props={})=>render(RecursiveBlockNode,{block:c,device:'desktop',...props})
let html=await renderCatalog();assert.match(html,/Описание центра/);assert.match(html,/Первый центр/);assert.match(html,/Второй центр/);assert.doesNotMatch(html,/Подробности отделения/)
route.query={[keys.entry]:'entry',[keys.tab]:'items'};html=await renderCatalog();assert.match(html,/Первое отделение/);assert.doesNotMatch(html,/Скрытое отделение|Чужое отделение/)
route.query={[keys.entry]:'entry',[keys.detail]:'detail'};html=await renderCatalog();assert.match(html,/Подробности отделения/);assert.match(html,/09:00–17:00/)
route.query={[keys.entry]:'entry',[keys.detail]:'foreign-detail'};html=await renderCatalog();assert.doesNotMatch(html,/Чужое отделение/);assert.match(html,/Описание центра/)
route.query={};html=await renderCatalog({editorMode:true,selectedId:'dh'});assert.match(html,/Подробности отделения/)
html=await render(RecursiveBlockNode,{block:createLayout('catalog','empty')});assert.match(html,/Информация готовится к публикации/)
const tree=ref([c]), selected=ref('cat'), view=ref({entry:'entry',tab:'description'}), commands=[]
const editor={scope:ref('page-1'),context:computed(()=>catalogContext(tree.value,selected.value)),view,allowed:id=>catalogAllowedChildren(tree.value,id),getRecord:id=>findBlock(tree.value,id),open:(id,tab='description')=>{commands.push(['open',id,tab]);selected.value=id;view.value={entry:id,tab}},insert:(type,parent)=>{commands.push(['insert',type,parent]);tree.value=insertBlock(JSON.parse(JSON.stringify(tree.value)),createLayout(type,'new-record'),parent)},rename:(...args)=>commands.push(['rename',...args]),remove:id=>commands.push(['remove',id]),duplicate:id=>commands.push(['duplicate',id]),reorder:(...args)=>commands.push(['reorder',...args])}
for(const [id,expected] of [['cat','Добавить существующий центр'],['entry','Название центра'],['detail','Сохранить общие сведения']]){selected.value=id;html=await render(BlockSettings,{block:findBlock(tree.value,id)},{catalogEditor:editor});assert.match(html,new RegExp(expected));if(id==='detail'){assert.match(html,/Сравнить с опубликованными сведениями/);assert.match(html,/Публикация в справочнике/)}}
// Actual Vue events, preserving legacy controls and forwarded updates, without DOM/browser.
const node=(tag,text='')=>({tag,text,props:{},style:{},children:[],parent:null,addEventListener(){},removeEventListener(){},focus(){},scrollIntoView(){},get options(){return this.children.filter(n=>n.tag==='option')},get value(){return this.props.value??''},set value(v){this.props.value=v}})
const remove=n=>{if(n.parent){const l=n.parent.children;l.splice(l.indexOf(n),1);n.parent=null}}
const {createApp}=createRenderer({createElement:tag=>node(tag),createText:text=>node('#text',text),createComment:text=>node('#comment',text),setText:(n,text)=>n.text=text,setElementText:(n,text)=>{n.text=text;n.children=[]},patchProp:(n,key,_old,value)=>n.props[key]=value,insert:(n,p,a)=>{remove(n);const i=a?p.children.indexOf(a):-1;p.children.splice(i<0?p.children.length:i,0,n);n.parent=p},remove,parentNode:n=>n.parent,nextSibling:n=>n.parent?.children[n.parent.children.indexOf(n)+1]??null})
const walk=(n,fn)=>fn(n)?n:n.children.map(c=>walk(c,fn)).find(Boolean)
const text=n=>n.text+n.children.map(text).join('')
const root=node('root');selected.value='cat';view.value={entry:'entry',tab:'description'}
const app=ui(createApp({render:()=>h(BlockSettings,{block:findBlock(tree.value,selected.value),onUpdateBlock:b=>Object.assign(findBlock(tree.value,b.id),b)})}));app.provide('catalogEditor',editor);app.mount(root)
walk(root,n=>n.props.id==='record-title-cat').props.onInput({target:{value:'Центры обновлены'}});await nextTick();assert.equal(tree.value[0].settings.title,'Центры обновлены')
walk(root,n=>n.tag==='input'&&n.props.type==='checkbox').props.onChange({target:{checked:false}});await nextTick();assert.equal(tree.value[0].settings.searchable,false)
walk(root,n=>n.tag==='button'&&text(n)==='Добавить центр').props.onClick();await nextTick();assert.deepEqual(commands.at(-1),['insert','catalogEntry','cat']);assert.equal(tree.value[0].children.at(-1).id,'new-record')
selected.value='detail';await nextTick();walk(root,n=>n.props.id==='record-title-detail').props.onInput({target:{value:'Отделение обновлено'}});await nextTick();assert.equal(findBlock(tree.value,'detail').settings.title,'Отделение обновлено');assert.equal(findBlock(tree.value,'detail').settings.directoryRevision,3);app.unmount()
// Public route selection forwards existing query and hash, and keeps only own keys.
route.query={keep:'yes'};const publicRoot=node('root');const publicApp=ui(createApp({render:()=>h(RecursiveBlockNode,{block:c})}));publicApp.mount(publicRoot)
const tab=walk(publicRoot,n=>n.tag==='button'&&n.props['data-tab']==='items');await tab.props.onClick();await nextTick();assert.deepEqual(pushed.at(-1),{query:{keep:'yes',[keys.entry]:'entry',[keys.tab]:'items'},hash:'#section-cat'});publicApp.unmount()
console.log('Catalog: all 35 editor/renderer bindings; 6 public SSR cases, 3 actual BlockSettings panels, 4 editor interactions and route query forwarding passed (mock router/storage).')
