import { register,createRequire } from 'node:module'
import assert from 'node:assert/strict'
register('./standalone-sfc-loader.mjs',import.meta.url)
const require=createRequire(import.meta.url)
const {createSSRApp,h,createRenderer,ref,nextTick}=require('vue')
const {renderToString}=require('vue/server-renderer')
const locations={organizations:'standalone/organizations',infpanel:'standalone/infpanel',statistic:'statistics',awards:'standalone/awards'}
const bindings={}
for(const [type,folder] of Object.entries(locations)){
 const renderer=(await import(`../app/components/Blocks/${folder}/renderer.js`))[type+'Renderer']
 const editor=(await import(`../app/components/Blocks/${folder}/editor.js`))[type+'Editor']
 assert.equal(renderer.type,type);assert.equal(editor.type,type);bindings[type]={renderer,editor}
}
const {getBlockEditor}=await import('../app/components/builder/settings/blockEditors.js')
const {getBlockDefinition,getBlockProps}=await import('../app/components/rendering/blockRegistry.js')
const {createBlockSettings}=await import('../app/stores/pageBuilderDefaults.js')
for(const [type,{renderer,editor}] of Object.entries(bindings)){
 assert.equal(getBlockEditor(type),editor);assert.equal(getBlockDefinition(type).component,renderer.component)
 const settings=createBlockSettings(type),b={id:'stable-id',type,settings}
 assert.deepEqual(getBlockProps(b),type==='organizations'?{title:settings.title,description:settings.description,items:settings.items,itemsPerView:settings.itemsPerView}:{settings})
}
assert.deepEqual(getBlockProps({type:'organizations'}),{title:undefined,description:undefined,items:[],itemsPerView:4})
function registerUi(app){app.component('UIcon',{render:()=>h('span')});app.component('NuxtLink',{props:['to'],setup:(p,{slots})=>()=>h('a',{href:p.to},slots.default?.())});return app}
async function render(component,props){return renderToString(registerUi(createSSRApp({render:()=>h(component,props)})))}
const settings={organizations:{title:'Партнёры',items:[{id:'one',name:'Организация',logo:'/images/a.png',url:'https://example.org/'}],itemsPerView:3},infpanel:{phone:'+7 (4162) 222-888',registryUrl:'https://example.org/',honorTitle:'Доска почёта',categories:[{id:'c',name:'Категория',employees:[{id:'e',name:'Врач'}]}]},statistic:{items:[{id:'s',label:'Пациенты',value:42,icon:'patients',suffix:'+'}]},awards:{title:'Награды',awards:[{id:'a',title:'Диплом',image:'/images/diploma.png'}]}}
const expected={organizations:'Организация',infpanel:'Запись на приём',statistic:'Пациенты',awards:'Диплом'}
const editorExpected={organizations:'Добавить организацию',infpanel:'Телефон колл-центра',statistic:'Добавить показатель',awards:'Добавить награду'}
for(const [type,{renderer,editor}] of Object.entries(bindings)){
 const html=await render(renderer.component,getBlockProps({type,settings:settings[type]}));assert.match(html,new RegExp(expected[type]))
 if(type==='organizations')assert.match(html,/href="https:\/\/example.org\/"/)
 if(type==='infpanel'){assert.match(html,/tel:\+74162222888/);assert.match(html,/Доска почёта/)}
 if(type==='statistic')assert.match(html,/42/)
 if(type==='awards')assert.match(html,/src="\/images\/diploma.png"/)
 assert.match(await render(editor.component,{settings:settings[type]}),new RegExp(editorExpected[type]))
}
// Lightweight host renderer exercises actual handlers without a browser or API.
const node=(tag,text='')=>({tag,text,props:{},children:[],parent:null,addEventListener(){},removeEventListener(){},focus(){},get options(){return this.children.filter(n=>n.tag==='option')},get value(){return this.props.value??''},set value(v){this.props.value=v}})
const remove=n=>{if(n.parent){const list=n.parent.children;list.splice(list.indexOf(n),1);n.parent=null}}
const {createApp}=createRenderer({createElement:tag=>node(tag),createText:text=>node('#text',text),createComment:text=>node('#comment',text),setText:(n,text)=>n.text=text,setElementText:(n,text)=>{n.text=text;n.children=[]},patchProp:(n,key,_old,value)=>n.props[key]=value,insert:(n,p,a)=>{remove(n);const i=a?p.children.indexOf(a):-1;p.children.splice(i<0?p.children.length:i,0,n);n.parent=p},remove,parentNode:n=>n.parent,nextSibling:n=>n.parent?.children[n.parent.children.indexOf(n)+1]??null})
const walk=(n,fn)=>fn(n)?n:n.children.map(c=>walk(c,fn)).find(Boolean)
const text=n=>n.text+n.children.map(text).join('')
const mount=(component,initial,props=(settings)=>({settings}))=>{const settings=ref(initial),root=node('root');const app=registerUi(createApp({render:()=>h(component,{...props(settings.value),onUpdateSetting:(key,value)=>settings.value={...settings.value,[key]:value}})}));app.mount(root);return {settings,root,app}}
const oldFetch=globalThis.fetch;globalThis.fetch=async()=>({ok:true,json:async()=>[]})
try {
 let m=mount(bindings.statistic.editor.component,settings.statistic)
 walk(m.root,n=>n.tag==='input'&&n.props.type==='number').props.onInput({target:{value:'-4'}});await nextTick();assert.equal(m.settings.value.items[0].value,0)
 walk(m.root,n=>n.tag==='input'&&n.props.type==='number').props.onInput({target:{value:'123'}});await nextTick();assert.equal(m.settings.value.items[0].value,123)
 walk(m.root,n=>n.tag==='button'&&text(n).includes('Добавить показатель')).props.onClick();await nextTick();assert.equal(m.settings.value.items.length,2)
 walk(m.root,n=>n.tag==='button'&&n.props['aria-label']==='Переместить запись ниже').props.onClick();await nextTick();assert.equal(m.settings.value.items[1].value,123)
 walk(m.root,n=>n.tag==='button'&&text(n)==='Удалить').props.onClick();await nextTick();assert.equal(m.settings.value.items.length,1);m.app.unmount()
 m=mount(bindings.infpanel.editor.component,settings.infpanel);walk(m.root,n=>n.props.id==='infpanel-phone').props.onInput({target:{value:'+7 999 000 00 00'}});await nextTick();assert.equal(m.settings.value.phone,'+7 999 000 00 00');m.app.unmount()
 for(const [type,label,key] of [['organizations','Добавить организацию','items'],['awards','Добавить награду','awards']]){
  m=mount(bindings[type].editor.component,{[key]:[]});walk(m.root,n=>n.tag==='button'&&text(n).includes(label)).props.onClick();await nextTick();assert.equal(m.settings.value[key].length,1);m.app.unmount()
 }
}finally{globalThis.fetch=oldFetch}
console.log('Standalone SSR + isolated Vue events: 4 renderers and 4 editors passed')
