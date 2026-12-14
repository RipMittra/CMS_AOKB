import { register,createRequire } from 'node:module'
import assert from 'node:assert/strict'
register('./composite-sfc-loader.mjs',import.meta.url)
const require=createRequire(import.meta.url)
const {createSSRApp,h,ref,createRenderer,nextTick}=require('vue')
const {renderToString}=require('vue/server-renderer')
const {getCompositeRenderer}=await import('../app/components/Blocks/composite/renderer.js')
const {getBlockEditor}=await import('../app/components/builder/settings/blockEditors.js')
const {createLayout}=await import('../app/shared/blocks/layouts.js')
const {insertBlock,moveBlock}=await import('../app/shared/blocks/tree.js')
const {tabQueryKey}=await import('../app/shared/contentNavigation.js')
const RecursiveBlockNode=(await import('../app/components/rendering/RecursiveBlockNode.vue')).default
const BlockSettings=(await import('../app/components/builder/settings/BlockSettings.vue')).default
const types=['container','section','columns2','columns3','textImage','cardGroup','card','tabs']
const heading=(id,title)=>({id,type:'heading',settings:{text:title,level:'h2'}})
const section=(id,title,children=[])=>({...createLayout('section',id),settings:{title},children})
const first=section('first','Первая вкладка',[heading('one','Первое содержимое')]);const second=section('second','Вторая вкладка',[heading('two','Второе содержимое')]);const hidden={...section('hidden','Скрытая вкладка',[heading('three','Скрытое содержимое')]),hidden:true}
const tabs={...createLayout('tabs','tabs'),children:[first,second,hidden]}
function registerUi(app){app.component('UIcon',{render:()=>h('span')});app.component('NuxtLink',{props:['to'],setup:(p,{slots})=>()=>h('a',{href:p.to},slots.default?.())});return app}
async function render(component,props,provided={}){const app=registerUi(createSSRApp({render:()=>h(component,props)}));for(const [k,v] of Object.entries(provided))app.provide(k,v);return renderToString(app)}
const disclosure={...section('details','Структура <больницы>',[heading('detail-child','Полное содержимое')]),settings:{title:'Структура <больницы>',collapsible:true}}
const closedDisclosure=await render(RecursiveBlockNode,{block:disclosure})
assert.match(closedDisclosure,/<details class="content-disclosure">/)
assert.match(closedDisclosure,/<summary>Структура &lt;больницы&gt;<\/summary>/)
assert.match(closedDisclosure,/Полное содержимое/)
assert.match(await render(RecursiveBlockNode,{block:disclosure,editorMode:true}),/<details class="content-disclosure" open>/)
for(const type of types){
 const renderer=getCompositeRenderer(type),editor=getBlockEditor(type)
 assert.equal(renderer.type,type);assert.equal(renderer.mode,type==='tabs'?'tabs':'grid');assert.equal(editor.type,type)
 let b=createLayout(type,type)
 if(type==='tabs')b=tabs
 else if(type==='cardGroup')b.children=[{...createLayout('card','card'),children:[heading('h','Содержимое карточки')]}]
 else if(type!=='textImage')b.children=[heading('h','Содержимое')]
 const html=await render(RecursiveBlockNode,{block:b,device:'desktop'})
 if(type==='tabs'){assert.match(html,/role="tablist"/);assert.match(html,/Первая вкладка/);assert.match(html,/Вторая вкладка/);assert.doesNotMatch(html,/Скрытая вкладка/);assert.match(html,/Второе содержимое/)}
 else {assert.match(html,/class="nested-grid"/);assert.match(html,type==='textImage'?/Введите текст секции/:/Содержимое/);assert.match(html,new RegExp(`--nested-columns:${type==='cardGroup' ? 1 : b.settings.layout.columns}`))}
 const editorHtml=await render(BlockSettings,{block:b})
 assert.match(editorHtml,type==='section'?/Название секции/:type==='tabs'?/Каждая вкладка/:/Добавляйте дочерние блоки/)
}
const nav={enabled:ref(true),query:ref({[tabQueryKey('tabs')]:'second'}),hash:ref(''),selectTab(){}}
const cardsForCount={...createLayout('cardGroup','counted-cards'),children:[
 {...createLayout('card','visible-card-1'),children:[heading('counted-heading-1','Первая')]},
 {...createLayout('card','visible-card-2'),children:[heading('counted-heading-2','Вторая')]},
 {...createLayout('card','hidden-card'),hidden:true,children:[heading('counted-heading-hidden','Скрытая')]},
]}
const countedHtml=await render(RecursiveBlockNode,{block:cardsForCount})
assert.match(countedHtml,/--nested-columns:2/)
assert.doesNotMatch(countedHtml,/Скрытая/)
const selected=await render(RecursiveBlockNode,{block:tabs},{pageBlockNavigation:nav});assert.match(selected,/aria-selected="true"[^>]*>Вторая вкладка/)
const editorSelected=await render(RecursiveBlockNode,{block:tabs,editorMode:true,selectedId:'two'});assert.match(editorSelected,/aria-selected="true"[^>]*>Вторая вкладка/)
const mobile=await render(RecursiveBlockNode,{block:{...createLayout('columns3','cols'),settings:{layout:{columns:3,gap:12},responsive:{mobile:{columns:2}}},children:[heading('a','Текст')]},device:'mobile'});assert.match(mobile,/--nested-columns:2/)
// Real Vue event forwarding in a lightweight non-browser host.
const node=(tag,text='')=>({tag,text,props:{},style:{},children:[],parent:null,addEventListener(){},removeEventListener(){},focus(){},get value(){return this.props.value??''},set value(v){this.props.value=v}})
const remove=n=>{if(n.parent){const l=n.parent.children;l.splice(l.indexOf(n),1);n.parent=null}}
const {createApp}=createRenderer({createElement:tag=>node(tag),createText:text=>node('#text',text),createComment:text=>node('#comment',text),setText:(n,text)=>n.text=text,setElementText:(n,text)=>{n.text=text;n.children=[]},patchProp:(n,key,_old,value)=>n.props[key]=value,insert:(n,p,a)=>{remove(n);const i=a?p.children.indexOf(a):-1;p.children.splice(i<0?p.children.length:i,0,n);n.parent=p},remove,parentNode:n=>n.parent,nextSibling:n=>n.parent?.children[n.parent.children.indexOf(n)+1]??null})
const walk=(n,fn)=>fn(n)?n:n.children.map(c=>walk(c,fn)).find(Boolean)
const text=n=>n.text+n.children.map(text).join('')
const state=ref(section('section','До')),root=node('root')
const app=registerUi(createApp({render:()=>h(BlockSettings,{block:state.value,onUpdateBlock:b=>state.value=b})}))
app.provide('builderCommands',{move:(id,parent,index)=>state.value=moveBlock([JSON.parse(JSON.stringify(state.value))],id,parent,index)[0],insert:(type,parent)=>state.value=insertBlock([JSON.parse(JSON.stringify(state.value))],createLayout(type,'new-tab'),parent)[0]})
app.mount(root)
walk(root,n=>n.props.id==='block-setting-title').props.onInput({target:{value:'После'}});await nextTick();assert.equal(state.value.settings.title,'После')
state.value=tabs;await nextTick()
walk(root,n=>n.tag==='button'&&text(n)==='Ниже'&&!n.props.disabled).props.onClick();await nextTick();assert.equal(state.value.children[0].id,'second')
walk(root,n=>n.tag==='button'&&text(n)==='Добавить вкладку').props.onClick();await nextTick();assert.equal(state.value.children.at(-1).id,'new-tab');app.unmount()
// ContentTabs actual selection event; hidden panels excluded.
const tabRoot=node('root'), Tabs=getCompositeRenderer('tabs').component
const tabApp=registerUi(createApp({render:()=>h(Tabs,{panels:tabs.children,blockId:'tabs'}, {default:({panel})=>h('p',panel.settings.title)})}));tabApp.mount(tabRoot)
const secondButton=walk(tabRoot,n=>n.tag==='button'&&text(n)==='Вторая вкладка');secondButton.props.onClick();await nextTick();assert.equal(secondButton.props['aria-selected'],true);assert.ok(!walk(tabRoot,n=>n.tag==='button'&&text(n)==='Скрытая вкладка'));tabApp.unmount()
console.log('Composite: 8 recursive public renders, 8 actual BlockSettings panels, 2 tab-selection SSR cases, mobile columns, section edit and tab reorder/insert/click passed')
