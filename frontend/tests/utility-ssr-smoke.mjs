import { register, createRequire } from 'node:module'
import assert from 'node:assert/strict'
register('./utility-sfc-loader.mjs',import.meta.url)
const require=createRequire(import.meta.url)
const { createSSRApp, h, createRenderer, ref, nextTick }=require('vue')
const { renderToString }=require('vue/server-renderer')
const load=async path=>(await import('../app/components/Blocks/basic/'+path)).default
const List=await load('list/List.vue'), Button=await load('button/Button.vue'), Divider=await load('divider/Divider.vue'), Table=await load('table/Table.vue')
const ListSettings=await load('list/ListSettings.vue'), ButtonSettings=await load('button/ButtonSettings.vue'), DividerSettings=await load('divider/DividerSettings.vue'), TableSettings=await load('table/TableSettings.vue')
const render=(component,settings)=>renderToString(createSSRApp({render:()=>h(component,{settings})}))
assert.match(await render(List,{title:'Список',items:['Один','Два'],listType:'number'}),/<ol[^>]*>.*Один.*Два.*<\/ol>/s)
assert.match(await render(List,{items:['<script>'],listType:'bullet'}),/<ul[^>]*>.*&lt;script&gt;.*<\/ul>/s)
for (const url of ['/contacts/','#anchor','mailto:test@example.org','tel:+7123','https://example.org']) assert.match(await render(Button,{text:'Ссылка',url}),/<a[^>]*href=/)
for (const url of ['//example.org','javascript:alert(1)','data:text/html,x','']) assert.match(await render(Button,{text:'Ссылка',url}),/<span[^>]*>Ссылка<\/span>/)
assert.match(await render(Divider,{}),/<hr[^>]*class="content-divider"/)
let html=await render(Table,{rows:[['A','B'],['1','2']],header:true,caption:'Пример'})
assert.match(html,/<caption[^>]*>Пример<\/caption>/); assert.match(html,/<th[^>]*scope="col">A<\/th>/); assert.match(html,/<td>2<\/td>/)
assert.doesNotMatch(await render(Table,{rows:[['A']],header:false}),/<thead/)
assert.match(await render(ListSettings,{items:['Пример']}),/Добавить пункт/)
assert.match(await render(ButtonSettings,{text:'Кнопка',url:'/contacts/'}),/Текст кнопки/)
assert.match(await render(DividerSettings,{}),/Разделитель не содержит текста/)
assert.match(await render(TableSettings,{rows:[['A','B']],header:true}),/1 строк × 2 столбцов/)
// Exercise actual Vue event handlers via a lightweight host renderer, without browser or API.
const node=(tag,text='')=>({tag,text,props:{},children:[],parent:null,addEventListener(){},removeEventListener(){},get options(){return this.children.filter(n=>n.tag==='option')},get value(){return this.props.value??''},set value(v){this.props.value=v}})
const remove=n=>{if(n.parent){const list=n.parent.children;list.splice(list.indexOf(n),1);n.parent=null}}
const { createApp }=createRenderer({
  createElement:tag=>node(tag),createText:text=>node('#text',text),createComment:text=>node('#comment',text),
  setText:(n,text)=>n.text=text,setElementText:(n,text)=>{n.text=text;n.children=[]},
  patchProp:(n,key,_old,value)=>n.props[key]=value,insert:(n,p,a)=>{remove(n);const i=a?p.children.indexOf(a):-1;p.children.splice(i<0?p.children.length:i,0,n);n.parent=p},remove,
  parentNode:n=>n.parent,nextSibling:n=>n.parent?.children[n.parent.children.indexOf(n)+1]??null,
})
const walk=(n,fn)=>fn(n)?n:n.children.map(c=>walk(c,fn)).find(Boolean)
const text=n=>n.text+n.children.map(text).join('')
const mount=(component,initial)=>{const settings=ref(initial),root=node('root');const app=createApp({render:()=>h(component,{settings:settings.value,onUpdateSetting:(key,value)=>settings.value={...settings.value,[key]:value},onReplaceSettings:value=>settings.value=value})});app.mount(root);return {settings,root,app}}
let {settings,root,app}=mount(ListSettings,{title:'Список',items:['A'],listType:'bullet'})
walk(root,n=>n.tag==='button'&&text(n).includes('Добавить пункт')).props.onClick();await nextTick();assert.deepEqual(settings.value.items,['A','Новый пункт']);walk(root,n=>n.tag==='input'&&n.props['aria-label']==='Пункт списка 2').props.onInput({target:{value:'B'}});await nextTick();assert.deepEqual(settings.value.items,['A','B']);walk(root,n=>n.tag==='button'&&n.props['aria-label']==='Удалить пункт 1').props.onClick();await nextTick();assert.deepEqual(settings.value.items,['B']);app.unmount()
;({settings,root,app}=mount(TableSettings,{rows:[['A']],header:true,caption:''}));walk(root,n=>n.tag==='button'&&text(n)==='+ Столбец').props.onClick();await nextTick();assert.deepEqual(settings.value.rows,[['A','']]);walk(root,n=>n.tag==='button'&&text(n)==='+ Строка').props.onClick();await nextTick();assert.deepEqual(settings.value.rows,[['A',''],['','']]);walk(root,n=>n.tag==='textarea').props.onInput({target:{value:'Новое'}});await nextTick();assert.equal(settings.value.rows[0][0],'Новое');app.unmount()
// CompileScript statically imports LinkPicker, so use the real child and invoke its component event handlers.
// A no-network API stub avoids any external request during onMounted.
const originalFetch=globalThis.fetch;globalThis.fetch=async()=>({ok:true,json:async()=>[]})
for(const initialText of ['', 'Моя подпись']){
  const value=ref({text:initialText,url:'',custom:'legacy'}),r=node('root')
  const a=createApp({render:()=>h(ButtonSettings,{settings:value.value,onUpdateSetting:(key,v)=>value.value={...value.value,[key]:v},onReplaceSettings:v=>value.value=v})});const vm=a.mount(r)
  const findComponent=(vnode,name)=>{if(!vnode)return; if(vnode.component){if(vnode.component.type.__name===name)return vnode.component; const f=findComponent(vnode.component.subTree,name);if(f)return f}if(Array.isArray(vnode.children))for(const c of vnode.children){const f=findComponent(c,name);if(f)return f}}
  const picker=findComponent(vm.$.subTree,'LinkPicker');assert.ok(picker);const contact={url:'/contacts/#contact-test',label:'Регистратура'};picker.emit('update:modelValue',contact.url);picker.emit('select-contact',contact);await nextTick();assert.equal(value.value.url,contact.url);assert.equal(value.value.text,initialText||contact.label);assert.equal(value.value.custom,'legacy');a.unmount()
}
globalThis.fetch=originalFetch
console.log('SSR smoke and isolated Vue event checks passed: four renderers and four settings panels')
