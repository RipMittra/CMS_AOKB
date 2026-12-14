import { register,createRequire } from 'node:module'
import assert from 'node:assert/strict'
register('./visual-sfc-loader.mjs',import.meta.url)
const require=createRequire(import.meta.url)
const {createSSRApp,h,createRenderer,ref,nextTick}=require('vue')
const {renderToString}=require('vue/server-renderer')
const base='../app/components/Blocks/visual/'
const bindings={}
for(const [type,folder] of [['hero','hero'],['demoBanner','demo-banner'],['slider','slider'],['infoTiles','info-tiles']]){
  const renderer=(await import(base+folder+'/renderer.js'))[type+'Renderer']
  const editor=(await import(base+folder+'/editor.js'))[type+'Editor']
  assert.equal(renderer.type,type);assert.equal(editor.type,type);bindings[type]={renderer,editor}
}
const {getBlockEditor}=await import('../app/components/builder/settings/blockEditors.js')
for(const [type,b] of Object.entries(bindings)) assert.equal(getBlockEditor(type),b.editor)
// Only Nuxt-specific presentation components are stubbed; actual Vue blocks/settings are loaded.
function registerUi(app){app.component('UIcon',{render:()=>h('span')});app.component('NuxtLink',{props:['to','external'],setup:(p,{slots})=>()=>h('a',{href:p.to},slots.default?.())});return app}
async function render(component,props){return renderToString(registerUi(createSSRApp({render:()=>h(component,props)})))}
const hero=bindings.hero.renderer.component,demo=bindings.demoBanner.renderer.component,slider=bindings.slider.renderer.component,tiles=bindings.infoTiles.renderer.component
const slides=[{id:'one',title:'Первый',descriptionHtml:'<p><strong>Описание</strong></p>',mediaType:'image',mediaUrl:'/images/a.png',showButton:true,buttonText:'Подробнее',buttonUrl:'/contacts/'},{id:'two',title:'Второй',mediaType:'video',mediaUrl:'/videos/b.mp4'}]
let html=await render(hero,{settings:{slides,autoplay:false}});assert.match(html,/<h1>Первый<\/h1>/);assert.match(html,/<strong>Описание<\/strong>/);assert.match(html,/src="\/images\/a.png"/)
assert.match(await render(hero,{settings:{title:'Старый баннер',description:'Старое описание'}}),/<h1>Старый баннер<\/h1>/)
assert.match(await render(hero,{settings:{slides:[slides[1]]}}),/<video[^>]*src="\/videos\/b.mp4"/)
html=await render(demo,{settings:{title:'Проверка',level:'h3',shape:'circle',image:'/images/a.png',primaryText:'Приём',primaryUrl:'/contacts/',secondaryText:'Опасная ссылка',secondaryUrl:'javascript:alert(1)'}});assert.match(html,/<h3[^>]*>Проверка<\/h3>/);assert.match(html,/banner-art-single circle/);assert.match(html,/src="\/images\/a.png"/);assert.match(html,/href="\/contacts\/"/);assert.doesNotMatch(html,/Опасная ссылка/)
assert.match(await render(demo,{settings:{title:'Коллаж',shape:'collage'}}),/banner-art/)
const slideSettings={slides:[{id:'a',image:'/images/1.png'},{id:'b',image:'/images/2.png'}]}
assert.deepEqual(bindings.slider.renderer.getProps({settings:slideSettings}),slideSettings)
assert.deepEqual(bindings.slider.renderer.getProps({}),{slides:[]})
assert.match(await render(slider,slideSettings),/\/images\/1.png/)
const tileSettings={title:'Плитки',searchable:true,filterable:true,items:[{id:'a',title:'Запись',category:'Пациенты',actionType:'internal',actionUrl:'/contacts/'},{id:'b',title:'Опасная',category:'Документы',actionType:'external',actionUrl:'javascript:alert(1)'}]}
html=await render(tiles,{settings:tileSettings});assert.match(html,/Поиск по названию/);assert.match(html,/Пациенты/);assert.match(html,/href="\/contacts\/"/);assert.doesNotMatch(html,/href="javascript:/)
assert.match(await render(bindings.hero.editor.component,{settings:{slides,autoplay:false}}),/Добавить слайд/)
assert.match(await render(bindings.demoBanner.editor.component,{settings:{image:'/images/a.png'}}),/Вернуть исходное изображение/)
assert.match(await render(bindings.slider.editor.component,{settings:slideSettings}),/URL изображения/)
assert.match(await render(bindings.infoTiles.editor.component,{settings:tileSettings}),/Добавить плитку/)
const styleEditor=(await import(base+'info-tiles/InfoTilesStyleSettings.vue')).default
assert.match(await render(styleEditor,{settings:tileSettings}),/Сетка плиток/)
// Lightweight host renderer exercises actual handlers without a browser or API.
const node=(tag,text='')=>({tag,text,props:{},children:[],parent:null,addEventListener(){},removeEventListener(){},focus(){},get options(){return this.children.filter(n=>n.tag==='option')},get value(){return this.props.value??''},set value(v){this.props.value=v}})
const remove=n=>{if(n.parent){const list=n.parent.children;list.splice(list.indexOf(n),1);n.parent=null}}
const {createApp}=createRenderer({createElement:tag=>node(tag),createText:text=>node('#text',text),createComment:text=>node('#comment',text),setText:(n,text)=>n.text=text,setElementText:(n,text)=>{n.text=text;n.children=[]},patchProp:(n,key,_old,value)=>n.props[key]=value,insert:(n,p,a)=>{remove(n);const i=a?p.children.indexOf(a):-1;p.children.splice(i<0?p.children.length:i,0,n);n.parent=p},remove,parentNode:n=>n.parent,nextSibling:n=>n.parent?.children[n.parent.children.indexOf(n)+1]??null})
const walk=(n,fn)=>fn(n)?n:n.children.map(c=>walk(c,fn)).find(Boolean)
const text=n=>n.text+n.children.map(text).join('')
const mount=(component,initial,props=(settings)=>({settings}))=>{const settings=ref(initial),root=node('root');const app=registerUi(createApp({render:()=>h(component,{...props(settings.value),onUpdateSetting:(key,value)=>settings.value={...settings.value,[key]:value}})}));app.mount(root);return {settings,root,app}}
const oldFetch=globalThis.fetch;globalThis.fetch=async()=>({ok:true,json:async()=>[]})
try {
  let {settings,root,app}=mount(hero,{slides,autoplay:false});walk(root,n=>n.props['aria-label']==='Следующий слайд').props.onClick();await nextTick();assert.ok(walk(root,n=>n.tag==='video'&&n.props.src==='/videos/b.mp4'));app.unmount()
  ;({settings,root,app}=mount(slider,slideSettings,v=>v));walk(root,n=>n.props['aria-label']==='Следующий слайд').props.onClick();await nextTick();assert.ok(walk(root,n=>n.props.style?.backgroundImage?.includes('/images/2.png')));app.unmount()
  ;({settings,root,app}=mount(bindings.hero.editor.component,{slides:[{...slides[0],showButton:false}],autoplay:false}));walk(root,n=>n.props.id==='hero-title-0').props.onInput({target:{value:'Изменён'}});await nextTick();assert.equal(settings.value.slides[0].title,'Изменён');walk(root,n=>n.tag==='button'&&text(n).includes('Добавить слайд')).props.onClick();await nextTick();assert.equal(settings.value.slides.length,2);app.unmount()
  ;({settings,root,app}=mount(bindings.demoBanner.editor.component,{image:'/images/a.png',shape:'circle'}));walk(root,n=>n.tag==='button'&&text(n).includes('Вернуть исходное изображение')).props.onClick();await nextTick();assert.equal(settings.value.image,'');app.unmount()
  ;({settings,root,app}=mount(bindings.slider.editor.component,slideSettings));walk(root,n=>n.tag==='input'&&n.props.placeholder==='/images/slide.jpg').props.onInput({target:{value:'/images/new.png'}});await nextTick();assert.equal(settings.value.slides[0].image,'/images/new.png');walk(root,n=>n.tag==='button'&&text(n).includes('Добавить слайд')).props.onClick();await nextTick();assert.equal(settings.value.slides.length,3);app.unmount()
  ;({settings,root,app}=mount(bindings.infoTiles.editor.component,tileSettings));walk(root,n=>n.tag==='button'&&text(n).includes('Добавить плитку')).props.onClick();await nextTick();assert.equal(settings.value.items.length,3);app.unmount()
  ;({settings,root,app}=mount(styleEditor,tileSettings));walk(root,n=>n.tag==='select').props.onChange({target:{value:'4'}});await nextTick();assert.equal(settings.value.columns,4);app.unmount()
}finally{globalThis.fetch=oldFetch}
console.log('Visual SSR + isolated Vue events: 4 renderers, 4 editors, tile style editor passed')
