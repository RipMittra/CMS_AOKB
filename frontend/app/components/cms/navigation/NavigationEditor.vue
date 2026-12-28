<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useNotificationSource } from "~/composables/useNotifications.js"
import { apiRequest } from '../../../api/index.js'
import { navigation } from '../../../shared/siteNavigation.js'
import { topicQuery, compactUrl } from '../../../shared/publicUrls.js'
import SiteNavigation from '../../site/SiteNavigation.vue'
const pages=ref([]),menu=ref([]),revision=ref(0),baseline=ref(''),busy=ref(false),error=ref(''),notice=ref('')
useTransportErrorSource(error)
useNotificationSource(notice, "info")
const canvas = ref(null)
const pan = ref({x:0,y:0})
const dragging = ref(false)
let drag = null
function resetView() { pan.value={x:0,y:0}; zoom.value=1 }
function startPan(event) {
  if (mode.value!=='scheme' || event.button!==0 || event.target.closest('button,a,input,select,textarea')) return
  drag={id:event.pointerId,x:event.clientX,y:event.clientY,origin:{...pan.value}}
  dragging.value=true
  event.currentTarget.setPointerCapture(event.pointerId)
  event.preventDefault()
}
function movePan(event) {
  if (!drag || drag.id!==event.pointerId) return
  pan.value={x:drag.origin.x+event.clientX-drag.x,y:drag.origin.y+event.clientY-drag.y}
}
function endPan(event) {
  if (!drag || drag.id!==event.pointerId) return
  if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId)
  drag=null
  dragging.value=false
}
function keyboardPan(event) {
  if (mode.value!=='scheme' || event.target!==canvas.value) return
  const offsets={ArrowLeft:[48,0],ArrowRight:[-48,0],ArrowUp:[0,48],ArrowDown:[0,-48]}
  if (event.key==='Home') { event.preventDefault();resetView();return }
  if (!offsets[event.key]) return
  event.preventDefault()
  const [x,y]=offsets[event.key]
  pan.value={x:pan.value.x+x,y:pan.value.y+y}
}
const active=ref(0),selection=ref({kind:'section'}),mode=ref('scheme'),zoom=ref(1),search=ref(''),preview=ref(false),collapsed=ref({})
onMounted(() => { if (window.matchMedia('(max-width:760px)').matches) mode.value='list' })
const section=computed(()=>menu.value[active.value]),group=computed(()=>section.value?.groups[selection.value.group])
const item=computed(()=>selection.value.kind==='section'?section.value:selection.value.kind==='group'?group.value:group.value?.links[selection.value.index])
const dirty=computed(()=>JSON.stringify(menu.value)!==baseline.value)
const targetPage=computed(()=>pages.value.find(p=>p.id===item.value?.target?.pageId))
const choices=computed(()=>pages.value.filter(p=>`${p.title} ${p.path}`.toLocaleLowerCase('ru').includes(search.value.toLocaleLowerCase('ru'))))
defineExpose({hasUnsaved:()=>dirty.value||busy.value})
function select(kind,g,index){selection.value={kind,group:g,index};search.value=''}
function chooseSection(i){active.value=i;select('section');resetView()}
function addGroup(){if(section.value.groups.length>=12)return;section.value.groups.push({title:'Новая группа',links:[]});select('group',section.value.groups.length-1)}
function addLink(g){if(section.value.groups[g].links.length>=30)return;section.value.groups[g].links.push({title:'Новый пункт',target:{pageId:null}});select('link',g,section.value.groups[g].links.length-1)}
function remove(){if(selection.value.kind==='link')group.value.links.splice(selection.value.index,1);else section.value.groups.splice(selection.value.group,1);select('section')}
function move(step){const isGroup=selection.value.kind==='group',rows=isGroup?section.value.groups:group.value.links,index=isGroup?selection.value.group:selection.value.index;if(index+step<0||index+step>=rows.length)return;const [row]=rows.splice(index,1);rows.splice(index+step,0,row);selection.value={...selection.value,[isGroup?'group':'index']:index+step}}
function reparent(value){const g=Number(value);if(g===selection.value.group||section.value.groups[g].links.length>=30)return;const [row]=group.value.links.splice(selection.value.index,1);section.value.groups[g].links.push(row);select('link',g,section.value.groups[g].links.length-1)}
async function refreshMaterials(){busy.value=true;error.value='';try{const r=await apiRequest('/cms/navigation/');pages.value=r.pages||[]}catch(e){error.value=e.message}finally{busy.value=false}}
function editorLink(t){const p=pages.value.find(p=>p.id===t?.pageId);if(!p)return '#';const topic=p.topics.find(x=>x.id===t.topicId);return '/preview?'+new URLSearchParams({page:'cms-'+p.id,...(topic?topicQuery(topic):{})})}
function title(i){return navigation[i]?.title||'Раздел'}
function describe(t){if(t?.url!==undefined)return t.url||'Укажите внешний адрес';const p=pages.value.find(p=>p.id===t?.pageId);return p?p.title+(p.topics.find(x=>x.id===t.topicId)?' → '+p.topics.find(x=>x.id===t.topicId).title:'')+(p.state==='draft'?' · черновик':''):'Выберите материал'}
function url(t){if(t?.url)return compactUrl(t.url);const p=pages.value.find(p=>p.id===t?.pageId);if(!p)return null;const topic=p.topics.find(x=>x.id===t.topicId);return p.path+(topic?'?'+new URLSearchParams(topicQuery(topic)):'')}
const previewMenu=computed(()=>menu.value.flatMap((s,i)=>{
  if(s.hidden)return []
  const groups=s.groups.map(g=>({title:g.title,links:g.links.filter(l=>!l.hidden).map(l=>({title:l.title,to:url(l.target)||'#'}))})).filter(g=>g.links.length)
  return [{id:s.id,title:title(i),to:url(s.target)||'#',...(groups.length?{groups}:{})}]
}))
function preventPreviewLink(event) {
  if(event.target.closest('a'))event.preventDefault()
}
async function request(action){busy.value=true;error.value='';notice.value='';try{const r=await apiRequest('/cms/navigation/',action?{method:'POST',body:JSON.stringify({action,revision:revision.value,...(action==='save'?{menu:menu.value}:{})})}:undefined);pages.value=r.pages||[];menu.value=r.menu||navigation.map(s=>({id:s.id,target:{url:s.to},groups:[]}));revision.value=r.revision;baseline.value=JSON.stringify(menu.value);select('section');if(action)notice.value=action==='save'?'Черновик сохранён. Меню на сайте не изменилось.':'Меню опубликовано.'}catch(e){error.value=e.message}finally{busy.value=false}}
onMounted(()=>request())
</script>
<template>
<section class="navigation-editor">
<header class="top"><div><h1>Навигация сайта</h1><p>Выберите пункт на схеме и настройте его справа.</p></div><div class="actions"><button @click="preview=!preview">Предпросмотр меню</button><button class="editor-button editor-button--primary" :disabled="busy||!dirty" @click="request('save')">Сохранить черновик</button><button :disabled="busy||dirty||!revision" @click="request('publish')">Опубликовать меню</button></div></header>
<p v-if="error" role="alert" class="error cms-context-error">{{error}} <button v-if="!menu.length" @click="request()">Повторить</button></p>
<div v-if="preview" class="menu-preview">
  <div class="preview-heading"><p>Черновик меню. Переходы отключены.</p><button type="button" aria-label="Закрыть предпросмотр" @click="preview=false"><UIcon name="i-tabler-x" :size="18" mode="svg" aria-hidden="true" /></button></div>
  <div class="site-shell menu-preview-site" @click.capture="preventPreviewLink" @auxclick.capture="preventPreviewLink">
    <SiteNavigation :menu="previewMenu" />
  </div>
</div>
<template v-if="section"><nav class="section-tabs" aria-label="Разделы сайта"><button v-for="(row,i) in menu" :key="row.id" :aria-pressed="active===i" @click="chooseSection(i)">{{title(i)}}{{row.hidden?' · скрыт':''}}</button></nav>
<div class="workspace" :inert="busy"><div class="canvas-shell"><div class="canvas-toolbar"><div class="actions"><button :aria-pressed="mode==='scheme'" @click="mode='scheme';resetView()">Схема</button><button :aria-pressed="mode==='list'" @click="mode='list'">Список</button></div><div v-if="mode==='scheme'" class="zoom-actions" role="group" aria-label="Масштаб схемы"><button type="button" aria-label="Уменьшить масштаб" title="Уменьшить масштаб" :disabled="zoom<=.6" @click="zoom=Math.max(.6,zoom-.1)">−</button><output class="zoom-value" aria-live="off">{{Math.round(zoom*100)}}%</output><button type="button" aria-label="Увеличить масштаб" title="Увеличить масштаб" :disabled="zoom>=1.5" @click="zoom=Math.min(1.5,zoom+.1)">+</button><button class="zoom-reset" type="button" @click="resetView()" title="Сбросить положение и масштаб" aria-label="Сбросить положение и масштаб"><UIcon name="i-tabler-refresh" aria-hidden="true" /></button></div></div>
<div v-if="mode==='scheme'" class="canvas-hint">Перетащите свободную область мышью · стрелки клавиатуры · Home — сброс</div>
<div ref="canvas" class="canvas" :class="[mode,{dragging}]" :tabindex="mode==='scheme'?0:undefined" aria-label="Рабочая область навигации"
  @pointerdown="startPan" @pointermove="movePan" @pointerup="endPan" @pointercancel="endPan" @lostpointercapture="endPan" @keydown="keyboardPan">
  <div class="tree" :style="mode==='scheme'?{transform:`translate(${pan.x}px, ${pan.y}px) scale(${zoom})`}:{}"><button class="node root-node" :class="{selected:selection.kind==='section',muted:section.hidden}" @click="select('section')"><small>Раздел сайта</small><strong>{{title(active)}}</strong><span>{{describe(section.target)}}</span></button>
<div class="branches"><section v-for="(g,gi) in section.groups" :key="gi" class="branch"><div class="group-node-row"><button class="node group-node" :class="{selected:selection.kind==='group'&&selection.group===gi}" @click="select('group',gi)"><small>Группа</small><strong>{{g.title}}</strong></button><button type="button" class="branch-toggle" :aria-label="collapsed[active+'-'+gi]?'Развернуть группу':'Свернуть группу'" :aria-expanded="!collapsed[active+'-'+gi]" @click="collapsed[active+'-'+gi]=!collapsed[active+'-'+gi]"><UIcon :name="collapsed[active+'-'+gi]?'i-tabler-chevron-right':'i-tabler-chevron-down'" :size="18" mode="svg" aria-hidden="true" /></button></div><div class="leaves" v-show="!collapsed[active+'-'+gi]"><button v-for="(link,li) in g.links" :key="li" class="node" :class="{selected:selection.kind==='link'&&selection.group===gi&&selection.index===li,muted:link.hidden}" @click="select('link',gi,li)"><small>{{link.hidden?'Скрыт':'Пункт меню'}}</small><strong>{{link.title}}</strong><span>{{describe(link.target)}}</span></button><button class="add" :disabled="g.links.length>=30" @click="addLink(gi)">+ Добавить пункт</button></div></section><button class="add" :disabled="section.groups.length>=12" @click="addGroup">+ Добавить группу</button></div></div></div></div>
<aside v-if="item" class="inspector"><h2>{{selection.kind==='section'?'Настройки раздела':selection.kind==='group'?'Настройки группы':'Настройки пункта'}}</h2><fieldset :disabled="busy"><label v-if="selection.kind!=='section'">Название в меню<input v-model="item.title" maxlength="120" /></label><strong v-else>{{title(active)}}</strong>
<template v-if="selection.kind!=='group'"><label>Куда ведёт<select :value="item.target.url==='/about/reviews/'?'reviews':item.target.url!==undefined?'external':'page'" @change="item.target=$event.target.value==='reviews'?{url:'/about/reviews/'}:$event.target.value==='external'?{url:''}:{pageId:null}"><option value="page">Страница или тема</option><option value="reviews">Отзывы посетителей</option><option value="external">Внешний ресурс</option></select></label><span v-if="item.target.url==='/about/reviews/'">Страница отзывов</span><label v-else-if="item.target.url!==undefined">Адрес ресурса<input v-model="item.target.url" type="url" placeholder="https://…" /></label><template v-else><button @click="refreshMaterials">Обновить материалы</button><label>Найти материал<input v-model="search" type="search" placeholder="Название страницы" /></label><label>Страница<select :value="item.target.pageId||''" @change="item.target={pageId:Number($event.target.value)||null}"><option value="">Выберите страницу</option><option v-if="targetPage&&!choices.includes(targetPage)" :value="targetPage.id">{{targetPage.title}}</option><option v-for="p in choices" :key="p.id" :value="p.id">{{p.title}}{{p.state==='draft'?' · черновик':''}}</option></select></label><label v-if="targetPage?.topics.length">Тема на странице<select :value="item.target.topicId||''" @change="item.target=$event.target.value?{pageId:targetPage.id,topicId:$event.target.value}:{pageId:targetPage.id}"><option value="">Начало страницы</option><option v-for="t in targetPage.topics" :key="t.id" :value="t.id">{{t.title}}</option></select></label><p v-if="item.target.topicId&&!targetPage?.topics.some(t=>t.id===item.target.topicId)" role="alert">Тема больше не найдена. Выберите другую.</p><a v-if="targetPage" :href="editorLink(item.target)" target="_blank" rel="noopener">Открыть содержание</a></template><label class="check"><input type="checkbox" :checked="!item.hidden" @change="item.hidden=!$event.target.checked" />Показывать в меню</label></template>
<label v-if="selection.kind==='link'">Группа<select :value="selection.group" @change="reparent($event.target.value)"><option v-for="(g,i) in section.groups" :key="i" :value="i">{{g.title}}</option></select></label><div v-if="selection.kind!=='section'" class="actions"><button @click="move(-1)">Выше</button><button @click="move(1)">Ниже</button><button class="danger" @click="remove">Убрать из меню</button></div><button v-if="selection.kind==='group'" @click="addLink(selection.group)">+ Добавить пункт</button><button v-if="selection.kind==='section'" @click="addGroup">+ Добавить группу</button></fieldset><p class="hint">Удаление пункта сохраняет материал. Изменения появятся на сайте после отдельной публикации меню и связанных материалов.</p></aside></div></template>
</section>
</template>
<style scoped>
.navigation-editor{padding:24px;color:#273443}.top,.actions,.canvas-toolbar,.section-tabs{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.top{justify-content:space-between;margin-bottom:16px}h1{font-size:26px;font-weight:700}h2{font-size:19px;font-weight:700;margin-bottom:20px}p{margin:8px 0;color:#586675}button,input,select{border:1px solid #bbc8d3;border-radius:8px;background:white;padding:9px 12px;color:inherit}button{cursor:pointer}button:disabled{opacity:.45;cursor:default}button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #ff8a36;outline-offset:2px}.section-tabs{margin-bottom:16px}.section-tabs [aria-pressed=true],.actions [aria-pressed=true]{background:#ffead8;border-color:#ef7a2c}.workspace{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:18px;align-items:start}.canvas-shell{border:1px solid #d5dfe6;border-radius:12px;overflow:hidden}.canvas-toolbar{padding:12px;justify-content:space-between}.canvas{height:65vh;min-height:450px;overflow:auto;background-color:#f0f4f7;background-image:radial-gradient(#bccbd8 1px,transparent 1px);background-size:18px 18px}.tree{padding:32px;min-width:500px}.node{display:grid;text-align:left;gap:7px;min-width:210px;max-width:320px;position:relative;box-shadow:0 3px 8px #18364f0d}.node small{font-size:11px;color:#687b8d}.node strong{font-size:15px}.node span{font-size:12px;color:#617487;overflow-wrap:anywhere}.selected{border:2px solid #ed7a2f;background:#fff9f3}.muted{opacity:.55}.branches{border-left:2px solid #bacbd8;margin-left:24px;padding:24px 0 0 30px;display:grid;gap:24px}.branch{position:relative}.branch:before{content:'';position:absolute;left:-32px;top:24px;width:32px;border-top:2px solid #bacbd8}.leaves{border-left:2px solid #bacbd8;margin-left:24px;padding:18px 0 0 26px;display:grid;grid-template-columns:repeat(2,minmax(210px,1fr));gap:12px}.add{border-style:dashed;color:#4b6a7f;justify-self:start}.inspector{padding:22px;border:1px solid #d5dfe6;border-radius:12px;background:#fff;position:sticky;top:16px}fieldset,label{display:grid;gap:9px;min-width:0}fieldset{gap:20px}.check{display:flex;align-items:center}.hint{font-size:12px;border-top:1px solid #dde4ea;padding-top:15px}.danger,.error{color:#a03928}.menu-preview{padding:16px;border:1px solid #d5dfe6;margin-bottom:16px;resize:horizontal;overflow:auto;max-width:100%;min-width:300px}.list{background:#f5f7f9}.list .tree{min-width:0;padding:16px}.list .branches,.list .leaves{display:grid;grid-template-columns:1fr;gap:8px;padding-top:8px}.list .node{max-width:none;box-shadow:none}.list .branch:before{display:none}@media(max-width:1000px){.workspace{grid-template-columns:1fr}.inspector{position:static}.canvas{height:50vh}.tree{min-width:400px}.leaves{grid-template-columns:1fr}}

.navigation-editor { height:100%; min-height:0; min-width:0; box-sizing:border-box; display:flex; flex-direction:column; gap:12px; overflow:hidden; padding:16px; }
.navigation-editor > :not(.workspace) { flex-shrink:0; }
.top,.section-tabs { margin-bottom:0; }
.workspace { flex:1 1 0; min-height:0; min-width:0; align-items:stretch; grid-template-columns:minmax(0,1fr) minmax(240px, min(320px,32%)); gap:12px; }
.canvas-shell { display:flex; flex-direction:column; min-width:0; min-height:0; }
.canvas-toolbar,.canvas-hint { flex:none; }
.zoom-actions{display:inline-flex;align-items:center;gap:4px;flex-wrap:nowrap}.zoom-actions button{display:inline-grid;place-items:center;flex:none;width:34px;height:34px;padding:0;border-radius:var(--editor-radius-sm)}.zoom-value{min-width:50px;text-align:center;font-size:13px;font-variant-numeric:tabular-nums}.zoom-actions .zoom-reset{margin-left:4px}
.canvas-hint { color:var(--editor-ink-soft); font-size:12px; padding:0 12px 8px; }
.canvas { flex:1 1 0; height:auto; min-height:0; min-width:0; }
.canvas.scheme { overflow:hidden; cursor:grab; touch-action:none; }
.canvas.scheme.dragging { cursor:grabbing; user-select:none; }
.canvas.scheme .tree { width:max-content; min-width:0; transform-origin:0 0; padding:24px; }
.canvas.scheme .tree button { cursor:pointer; }
.canvas.scheme .node { width:240px; max-width:280px; min-width:0; }
.canvas.list { overflow:auto; overscroll-behavior:contain; }
.canvas.list .tree { width:auto; }
.branches,.list .branches { position:relative; border-left:0; margin-left:24px; padding:18px 0 0 28px; gap:14px; }
.branch { min-width:0; }
.branch:before,.list .branch:before { display:block; content:''; position:absolute; left:-28px; top:-14px; height:calc(14px + 24px); width:28px; border:0; border-left:2px solid #aebfce; border-bottom:2px solid #aebfce; border-radius:0 0 0 7px; }
.branch:not(:last-of-type):after { content:''; position:absolute; left:-28px; top:24px; bottom:0; border-left:2px solid #aebfce; pointer-events:none; }
.branch:first-child:before { top:-18px; height:42px; }
.group-node-row { display:flex; align-items:center; gap:6px; min-width:0; }
.branch-toggle { display:grid; place-items:center; flex:none; width:32px; height:32px; padding:0; }
.leaves,.list .leaves { display:grid; grid-template-columns:minmax(0,1fr); gap:8px; border:0; margin-left:20px; padding:14px 0 0 24px; }
.leaves > * { position:relative; }
.leaves > *::before { content:''; position:absolute; left:-24px; top:-8px; width:24px; height:calc(50% + 8px); border-left:2px solid #aebfce; border-bottom:2px solid #aebfce; border-radius:0 0 0 6px; pointer-events:none; }
.leaves > :first-child::before { top:-14px; height:calc(50% + 14px); }
.leaves > :not(:last-child)::after { content:''; position:absolute; left:-24px; top:50%; bottom:0; border-left:2px solid #aebfce; pointer-events:none; }
.list .node { min-width:0; width:100%; }
.list .root-node { width:auto; }
.node { overflow-wrap:anywhere; border-width:1px; }
.node.selected { border-color:var(--editor-accent); box-shadow:0 0 0 1px var(--editor-accent); }
.inspector { position:static; top:auto; min-height:0; min-width:0; overflow:auto; overscroll-behavior:contain; scrollbar-gutter:stable; padding:16px; }
.inspector h2 { margin:0 0 14px; }
.inspector fieldset { gap:14px; padding:0; border:0; min-inline-size:0; }
.inspector :is(input:not([type=checkbox]),select,button) { width:100%; min-width:0; max-width:100%; box-sizing:border-box; }
.inspector .actions button { width:auto; flex:1 1 auto; }
.inspector label,.inspector a { overflow-wrap:anywhere; }
.menu-preview { resize:none; overflow:auto; max-height:min(38dvh,350px); min-width:0; margin:0; padding:10px; }
.preview-heading { display:flex; justify-content:space-between; align-items:center; gap:8px; }
.preview-heading button { display:grid; place-items:center; flex:none; width:34px; height:34px; padding:0; }
.menu-preview-site { min-height:64px; }
.menu-preview-site :deep(.navigation-panel) { position:relative; top:auto; box-shadow:none; }
@media(max-width:1000px) {
  .workspace { grid-template-columns:minmax(0,1fr) minmax(220px,32%); }
}
@media(max-width:760px) {
  .navigation-editor { padding:8px; gap:6px; }
  .workspace { grid-template-columns:minmax(0,1fr); grid-template-rows:minmax(0,1.3fr) minmax(0,1fr); gap:8px; }
  .canvas-hint { display:none; }
  .top h1 { font-size:20px; }
  .top p { display:none; }
}

</style>
