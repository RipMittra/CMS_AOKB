import {register,createRequire} from 'node:module'
import assert from 'node:assert/strict'
import {NuxtLink} from './domain-nuxt-components.mjs'
register('./domain-sfc-loader.mjs',import.meta.url)
const require=createRequire(import.meta.url)
const {createSSRApp,h,ref,createRenderer,nextTick}=require('vue')
const {renderToString}=require('vue/server-renderer')
const route={path:'/test/',query:{},hash:''}
const requested=[]
const selectedContent={schemaVersion:2,blocks:[{id:'profile-heading',type:'heading',name:'Заголовок',data:{text:'Опубликованный профиль',level:'h2'},style:{},responsive:{}}]}
const published=[{id:'main',type:'contactDirectory',settings:{siteContacts:true,entries:[{id:'one',name:'Опубликованный контакт',phone:'+7 (4162) 222-888'},{id:'two',name:'Второй контакт',phone:'+7 (4162) 333-999'}]}}]
globalThis.useRoute=()=>route
globalThis.useSeoMeta=()=>{}
globalThis.useRouter=()=>({currentRoute:ref(route),push:()=>{}})
globalThis.usePublishedContacts=()=>({data:ref(published),error:ref(null),status:ref('success')})
globalThis.useFetch=(url,options)=>{requested.push({url,options});return {data:ref(url==='/_cms-public/services'?{items:[{id:'s',path:'/services/test/',title:'Опубликованная услуга'}],total:1,categories:[],locations:[],next_offset:null}:url==='/api/public/employees/resolve/'?{items:[{id:'profile-1',name:'Опубликованный врач',position:'Врач'}]}:(typeof url!=='string' && url.value==='/api/public/employees/1/'?{name:'Врач',content:selectedContent}:{items:[{id:'n',title:'Опубликованная новость'}]})),error:ref(null),status:ref('success'),refresh:()=>{}}}
const locations={services:'domain/services',news:'domain/news',departments:'domain/departments',contacts:'domain/contacts',employees:'employees',serviceCatalog:'domain/service-catalog',contactDirectory:'domain/contacts',contactMap:'domain/contacts'}
const bindings={}
for(const [type,folder] of Object.entries(locations)){
 const renderer=(await import(`../app/components/Blocks/${folder}/renderer.js`))[type+'Renderer']
 const editor=(await import(`../app/components/Blocks/${folder}/editor.js`))[type+'Editor']
 assert.equal(renderer.type,type);assert.equal(editor.type,type);bindings[type]={renderer,editor}
}
const {getBlockEditor}=await import('../app/components/builder/settings/blockEditors.js')
const {getBlockDefinition,getBlockProps}=await import('../app/components/rendering/blockRegistry.js')
const {DEFAULT_MAP_EMBED_URL}=await import('../app/shared/contactLinks.js')
for(const [type,{renderer,editor}] of Object.entries(bindings)){
 assert.equal(getBlockEditor(type),editor);assert.equal(getBlockDefinition(type).component,renderer.component)
 const b={id:'stable-id',type,settings:{title:'Тест'}}
 assert.deepEqual(getBlockProps(b),['serviceCatalog','contactDirectory'].includes(type)?{settings:b.settings,blockId:b.id}:{settings:b.settings})
 if(['contactDirectory','contactMap'].includes(type))assert.deepEqual(editor.getProps({block:b}),{type,blockId:b.id})
 if(['contacts','departments'].includes(type))assert.deepEqual(editor.getProps({block:b}),{blockId:b.id})
}
function registerUi(app){app.component('UIcon',{render:()=>h('span')});app.component('NuxtLink',NuxtLink);app.component('UEditor',{props:['modelValue'],setup:(p,{slots})=>()=>h('div',[h('div',p.modelValue),slots.default?.({editor:{}})])});for(const name of ['UEditorToolbar','UEditorSuggestionMenu','UButton'])app.component(name,{render:()=>h('span')});return app}
async function render(component,props){return renderToString(registerUi(createSSRApp({render:()=>h(component,props)})))}
const renderBlock=(type,settings)=>render(bindings[type].renderer.component,getBlockProps({id:'stable-id',type,settings}))
const compactPeople=await renderBlock('employees',{presentation:'people',items:[{name:'Первый',phone:'+7 (4162) 238-522',phoneLabel:'Приёмная'},{name:'Второй',phone:'javascript:alert(1)'},{name:'Третий'}]})
assert.match(compactPeople,/--employee-columns:3/)
assert.match(compactPeople,/href="tel:\+74162238522"/)
assert.doesNotMatch(compactPeople,/href="javascript:/)
const twoContacts=await renderBlock('contactDirectory',{entries:[{name:'Первая организация',phone:''},{name:'Вторая организация',phone:''}]})
assert.match(twoContacts,/--contact-columns:2/)
let html=await renderBlock('services',{items:[{title:'Безопасная',url:'/contacts/'},{title:'Опасная',url:'javascript:alert(1)'}]});assert.match(html,/href="\/contacts\/"/);assert.doesNotMatch(html,/href="javascript:/)
html=await renderBlock('news',{items:[{id:'n',title:'Новость',date:'2026-01-02',description:'Описание',linkUrl:'/news/test/'}]});assert.match(html,/Новость/);assert.match(html,/href="\/news\/test\/"/)
for(const type of ['contacts','departments']){html=await renderBlock(type,{title:'Заголовок',descriptionHtml:'<p><strong>Форматированный текст</strong></p>'});assert.match(html,/<strong>Форматированный текст<\/strong>/)}
html=await renderBlock('employees',{items:[{id:'profile-1',name:'Старая копия'},{id:'manual',name:'Ручная карточка'}]});assert.match(html,/Опубликованный врач/);assert.match(html,/Ручная карточка/);assert.doesNotMatch(html,/Старая копия/)
html=await renderBlock('serviceCatalog',{title:'Каталог услуг',searchable:true});assert.match(html,/Опубликованная услуга/);assert.ok(requested.some(r=>r.url==='/_cms-public/services'&&r.options.key==='services-catalog-stable-id'))
html=await renderBlock('contactDirectory',{title:'Контакты',entries:[{id:'local',name:'Регистратура',phone:'+7 (4162) 222-888'}]});assert.match(html,/Регистратура/);assert.match(html,/tel:\+74162222888/);assert.match(html,/contact-73-74-61-62-6c-65-2d-69-64--6c-6f-63-61-6c/)
html=await renderBlock('contactMap',{title:'Карта',mapUrl:DEFAULT_MAP_EMBED_URL});assert.match(html,/<iframe/);assert.match(html,/openstreetmap\.org/)
html=await renderBlock('contactDirectory',{title:'Контакты',entries:[],contactMode:'selected',selectedContactIds:['one']});assert.match(html,/Опубликованный контакт/)
html=await renderBlock('contactDirectory',{title:'Контакты',entries:[],contactMode:'selected',sourceBlockId:'main',selectedContactIds:['two','missing','one']});assert.ok(html.indexOf('Второй контакт')<html.indexOf('Опубликованный контакт'));assert.match(html,/id="contact-6d-61-69-6e--6f-6e-65"/)
const originalUsePublishedContacts=globalThis.usePublishedContacts
globalThis.usePublishedContacts=()=>({data:ref(undefined),error:ref(new Error('offline')),status:ref('error')})
html=await renderBlock('contactDirectory',{entries:[{id:'stale',name:'Устаревшая копия'}],contactMode:'selected',selectedContactIds:['one']});assert.match(html,/Не удалось загрузить контакты/);assert.doesNotMatch(html,/Устаревшая копия/)
globalThis.usePublishedContacts=originalUsePublishedContacts
route.query={id:'1'};html=await renderBlock('employees',{displayMode:'selected'});assert.match(html,/Опубликованный профиль/);route.query={}
const editorCases={services:[{items:[]},'Добавить раздел'],news:[{items:[]},'Что показывать'],contacts:[{description:'Текст'},'Описание'],departments:[{description:'Текст'},'Описание'],employees:[{items:[]},'Содержимое блока'],serviceCatalog:[{},'Показывать поиск'],contactDirectory:[{entries:[]},'Заголовок'],contactMap:[{},'Адрес для посетителей']}
for(const [type,[settings,expected]] of Object.entries(editorCases)){
 const editor=bindings[type].editor;const props={settings,...editor.getProps?.({block:{id:'stable-id',type}})}
 assert.match(await render(editor.component,props),new RegExp(expected))
}
// Administrative directory modes still use the same editors and suppress page-selection controls.
html=await render(bindings.news.editor.component,{settings:{items:[]},directoryMode:true});assert.match(html,/Добавить новость/);assert.doesNotMatch(html,/Что показывать/)
html=await render(bindings.contactDirectory.editor.component,{type:'contactDirectory',settings:{entries:[]},directoryMode:true});assert.match(html,/Заголовок/)
// Exercise actual editor event forwarding using a minimal non-browser Vue host.
const node=(tag,text='')=>({tag,text,props:{},children:[],parent:null,addEventListener(){},removeEventListener(){},get options(){return this.children.filter(n=>n.tag==='option')},get value(){return this.props.value??''},set value(v){this.props.value=v}})
const remove=n=>{if(n.parent){const list=n.parent.children;list.splice(list.indexOf(n),1);n.parent=null}}
const {createApp}=createRenderer({createElement:tag=>node(tag),createText:text=>node('#text',text),createComment:text=>node('#comment',text),setText:(n,text)=>n.text=text,setElementText:(n,text)=>{n.text=text;n.children=[]},patchProp:(n,key,_old,value)=>n.props[key]=value,insert:(n,p,a)=>{remove(n);const i=a?p.children.indexOf(a):-1;p.children.splice(i<0?p.children.length:i,0,n);n.parent=p},remove,parentNode:n=>n.parent,nextSibling:n=>n.parent?.children[n.parent.children.indexOf(n)+1]??null})
const walk=(n,fn)=>fn(n)?n:n.children.map(c=>walk(c,fn)).find(Boolean)
const mount=(type,initial)=>{const settings=ref(initial),root=node('root'),editor=bindings[type].editor, events=[];const app=registerUi(createApp({render:()=>h(editor.component,{settings:settings.value,...editor.getProps?.({block:{id:'stable-id',type}}),onUpdateSetting:(key,value)=>{events.push(['update',key]);settings.value={...settings.value,[key]:value}},onReplaceSettings:value=>{events.push(['replace']);settings.value=value}})}));app.mount(root);return {settings,root,app,events}}
for(const type of ['contacts','departments']){
 const {settings,root,app}=mount(type,{title:'До',description:'Текст'});walk(root,n=>n.props.id==='block-title').props.onInput({target:{value:'После'}});await nextTick();assert.equal(settings.value.title,'После');app.unmount()
}
{
 const {settings,root,app}=mount('serviceCatalog',{searchable:true});walk(root,n=>n.tag==='input'&&n.props.type==='checkbox').props.onChange({target:{checked:false}});await nextTick();assert.equal(settings.value.searchable,false);app.unmount()
}
{
 const {settings,root,app,events}=mount('contactDirectory',{entries:[],contactMode:'selected',selectedContactIds:[]});
 const checkbox=walk(root,n=>n.tag==='input'&&n.props.type==='checkbox');assert.ok(checkbox);checkbox.props.onChange({target:{checked:true}});await nextTick();
 assert.deepEqual(settings.value,{entries:[],contactMode:'selected',sourceBlockId:'main',selectedContactIds:['one']});assert.deepEqual(events,[['replace']]);app.unmount()
}
console.log('Domain SSR and Vue events: 8 renderer and editor bindings, 12 public renders, 8 editor panels, 2 shared directory modes, 4 editor event checks passed with mocked APIs')
