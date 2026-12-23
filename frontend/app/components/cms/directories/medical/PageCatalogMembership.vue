<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useNotificationSource } from "~/composables/useNotifications.js"
import { createUuid } from '../../../../shared/cryptoCompat.js'
import {apiRequest} from '../../../../api/index.js'
const props=defineProps({section:{type:String,default:'centers'}})
const emit=defineEmits(['edit-page'])
const page=ref(null),doc=ref(null),catalogId=ref(''),entryId=ref(''),error=ref(''),notice=ref(''),busy=ref(false),original=ref(''),sourceSection=ref('services'),sourcePage=ref(null),sourceEntryId=ref(''),sourceDetailId=ref('')
useTransportErrorSource(error)
useNotificationSource(notice, "info")
function catalogs(nodes){return (nodes??[]).flatMap(b=>[...(b.type==='catalog'?[b]:[]),...catalogs(b.children)])}
const roots=computed(()=>catalogs(doc.value?.blocks))
const catalog=computed(()=>roots.value.find(x=>x.id===catalogId.value)??roots.value[0])
const entries=computed(()=>(catalog.value?.children??[]).filter(x=>x.type==='catalogEntry'))
const entry=computed(()=>entries.value.find(x=>x.id===entryId.value))
const details=computed(()=>(entry.value?.children??[]).filter(x=>x.type==='catalogDetail'))
const dirty=computed(()=>doc.value&&JSON.stringify(doc.value)!==original.value)
const sourceEntries=computed(()=>catalogs(sourcePage.value?.draft?.content?.blocks).flatMap(root=>(root.children??[]).filter(row=>row.type==='catalogEntry')))
const sourceEntry=computed(()=>sourceEntries.value.find(row=>row.id===sourceEntryId.value))
const sourceDetails=computed(()=>(sourceEntry.value?.children??[]).filter(row=>row.type==='catalogDetail'))
defineExpose({hasUnsaved:()=>busy.value||dirty.value})
async function run(fn){busy.value=true;error.value='';notice.value='';try{await fn()}catch(e){error.value=e.message}finally{busy.value=false}}
function load(){return run(async()=>{if(dirty.value)throw Error('Сначала сохраните состав или отмените правки.');const list=await apiRequest('/cms/pages/');const foundPage=list.find(x=>x.draft.draft_path==='/'+props.section+'/');if(!foundPage)throw Error('Страница раздела не найдена.');const content=structuredClone(foundPage.draft.content);page.value=foundPage;doc.value=content;original.value=JSON.stringify(content);catalogId.value=roots.value[0]?.id||'';entryId.value='';sourceSection.value=props.section;sourcePage.value=foundPage;sourceEntryId.value='';sourceDetailId.value=''})}
function save(){return run(async()=>{const response=await apiRequest('/cms/pages/'+page.value.id+'/',{method:'PATCH',body:JSON.stringify({operation_id:createUuid(),expected_revision:page.value.draft_revision,changes:{content:doc.value}})});const content=structuredClone(response.draft.content);page.value=response;doc.value=content;original.value=JSON.stringify(content);notice.value='Состав сохранён в черновике страницы. Общий справочник, публикация и меню не изменены.'})}
function add(parent,type,title){parent.children??=[];parent.children.push({id:createUuid(),type,name:title,data:{title},style:{},responsive:{},children:[]})}
function move(parent,row,delta){const list=parent.children,index=list.indexOf(row),other=index+delta;if(other>=0&&other<list.length)[list[index],list[other]]=[list[other],list[index]]}
function rename(row,event){row.data.title=event.target.value;row.name=row.data.title}
function remove(parent,row){parent.children=parent.children.filter(x=>x!==row)}
async function loadSource(){await run(async()=>{const list=await apiRequest('/cms/pages/');sourcePage.value=list.find(row=>row.draft.draft_path==='/'+sourceSection.value+'/')??null;sourceEntryId.value='';sourceDetailId.value='';if(!sourcePage.value)throw Error('Список источника не найден.')})}
function chooseSource(){const selected=sourceDetailId.value?sourceDetails.value.find(row=>row.id===sourceDetailId.value):sourceEntry.value;const parent=sourceDetailId.value?entry.value:catalog.value;if(!selected||!parent){error.value='Выберите запись и место для её добавления.';return}const copy=structuredClone(selected);function ids(nodes){for(const row of nodes){row.id=createUuid();if(row.data){for(const key of ['directoryId','directoryRevision','directoryPublishedRevision'])delete row.data[key]}ids(row.children??[])}}ids([copy]);parent.children??=[];parent.children.push(copy);notice.value='Копия добавлена в черновик страницы. Список источника не изменён.'}
onMounted(load)
</script>
<template><section class="membership"><fieldset :disabled="busy" style="border:0;min-width:0;padding:0">
 <h2>{{section==='centers'?'Состав центров и отделений':'Состав подразделений страницы «Услуги»'}}</h2>
 <p class="membership-hint">Состав и порядок черновика страницы. Содержимое карточек редактируется в конструкторе. Удаление из списка не удаляет запись справочника.</p>
 <p v-if="error" role="alert" class="cms-context-error">{{error}}</p>
 <div class="membership-toolbar"><button :disabled="busy||dirty" @click="load"><UIcon name="i-tabler-refresh" aria-hidden="true" /> Загрузить состав</button></div>
 <template v-if="catalog">
  <label>Список страницы<select v-model="catalogId"><option v-for="root in roots" :key="root.id" :value="root.id">{{root.data.title||root.name}}</option></select></label>
  <div class="membership-columns"><section class="membership-list"><div class="membership-list-header"><h3>{{section==='centers'?'Центры':'Подразделения'}} <span class="membership-count">{{entries.length}}</span></h3><button :disabled="busy" @click="add(catalog,'catalogEntry',section==='centers'?'Новый центр':'Новое подразделение')"><UIcon name="i-tabler-plus" aria-hidden="true" /> {{section==='centers'?'Добавить центр':'Добавить подразделение'}}</button></div>
  <article v-for="row in entries" :key="row.id" class="membership-row" :class="{'membership-row--selected':entryId===row.id}"><label class="membership-name"><span class="sr-only">Название</span><input :value="row.data.title" maxlength="300" aria-label="Название записи" @input="rename(row,$event)" /></label>
   <div class="membership-actions"><label class="visibility-control"><input v-model="row.hidden" type="checkbox" /> Скрыть</label>
   <button class="icon-action" type="button" :aria-label="'Показать отделения: '+row.data.title" :title="'Показать отделения: '+row.data.title" @click="entryId=row.id"><UIcon name="i-tabler-list" aria-hidden="true" /></button><button class="icon-action" type="button" aria-label="Переместить выше" title="Переместить выше" @click="move(catalog,row,-1)"><UIcon name="i-tabler-arrow-up" aria-hidden="true" /></button><button class="icon-action" type="button" aria-label="Переместить ниже" title="Переместить ниже" @click="move(catalog,row,1)"><UIcon name="i-tabler-arrow-down" aria-hidden="true" /></button><button class="icon-action icon-action--danger" type="button" aria-label="Удалить из чернового списка" title="Удалить из чернового списка" @click="remove(catalog,row)"><UIcon name="i-tabler-trash" aria-hidden="true" /></button></div>
  </article>
  </section><section v-if="entry" class="membership-details"><div class="membership-list-header"><h3>Отделения <span class="membership-count">{{details.length}}</span><small>{{entry.data.title}}</small></h3><button @click="add(entry,'catalogDetail','Новое отделение')"><UIcon name="i-tabler-plus" aria-hidden="true" /> Добавить отделение</button></div>
   <article v-for="row in details" :key="row.id" class="membership-row"><label class="membership-name"><span class="sr-only">Название</span><input :value="row.data.title" maxlength="300" aria-label="Название отделения" @input="rename(row,$event)" /></label><div class="membership-actions"><label class="visibility-control"><input v-model="row.hidden" type="checkbox" /> Скрыть</label><button class="icon-action" type="button" aria-label="Переместить выше" title="Переместить выше" @click="move(entry,row,-1)"><UIcon name="i-tabler-arrow-up" aria-hidden="true" /></button><button class="icon-action" type="button" aria-label="Переместить ниже" title="Переместить ниже" @click="move(entry,row,1)"><UIcon name="i-tabler-arrow-down" aria-hidden="true" /></button><button class="icon-action icon-action--danger" type="button" aria-label="Удалить из чернового списка" title="Удалить из чернового списка" @click="remove(entry,row)"><UIcon name="i-tabler-trash" aria-hidden="true" /></button></div></article>
  </section></div>
  <details><summary>Добавить копию из другого списка</summary><p>Выберите список страницы. Копия не изменяет исходную запись.</p>
   <label>Источник<select v-model="sourceSection" @change="loadSource"><option value="services">Отделения услуг</option><option value="centers">Центры и их отделения</option></select></label>
   <label>Запись списка<select v-model="sourceEntryId" @change="sourceDetailId=''"><option value="">Выберите запись</option><option v-for="row in sourceEntries" :key="row.id" :value="row.id">{{row.data?.title||row.name}}</option></select></label>
   <label v-if="sourceDetails.length">Отделение записи<select v-model="sourceDetailId"><option value="">Добавить всю запись</option><option v-for="row in sourceDetails" :key="row.id" :value="row.id">{{row.data?.title||row.name}}</option></select></label>
   <button :disabled="busy||!sourceEntryId||(!!sourceDetailId&&!entry)" @click="chooseSource">Добавить выбранную копию</button>
  </details>
  <div class="membership-toolbar membership-toolbar--footer"><button class="primary-action" :disabled="busy||!dirty" @click="save"><UIcon name="i-tabler-device-floppy" aria-hidden="true" /> Сохранить состав</button><button :disabled="busy||!dirty" @click="doc=JSON.parse(original)">Отменить правки</button>
  <button :disabled="busy||dirty" @click="emit('edit-page',page.id)"><UIcon name="i-tabler-external-link" aria-hidden="true" /> Открыть в конструкторе</button></div>
 </template>
</fieldset></section></template>
<style scoped>
.membership{min-width:0;padding:20px 24px;color:var(--editor-ink);font-size:14px;line-height:1.45}
.membership h2{margin:0 0 4px;font-size:20px}.membership h3{margin:20px 0 8px;font-size:16px}
.membership-hint{max-width:76ch;margin:0 0 14px;color:var(--editor-ink-soft)}
fieldset{min-width:0}.membership label{display:block;margin:10px 0 6px}.membership input:not([type=checkbox]),.membership select{display:block;box-sizing:border-box;width:100%;max-width:100%;min-height:38px;padding:7px 10px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);background:var(--editor-surface);color:var(--editor-ink);font:inherit}
.membership button{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:36px;margin:2px 6px 2px 0;padding:7px 11px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);background:var(--editor-surface);color:var(--editor-ink);font:inherit;cursor:pointer}
.membership button:hover:not(:disabled){background:var(--editor-canvas)}.membership button:disabled{opacity:.5;cursor:default}.membership :is(button,input,select,summary):focus-visible{outline:2px solid var(--editor-focus);outline-offset:2px}
.membership-toolbar{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}.membership-toolbar--footer{padding-top:12px;border-top:1px solid var(--editor-border)}.membership .primary-action{background:var(--editor-accent);border-color:var(--editor-accent);font-weight:600}
.membership-row{display:flex;align-items:center;gap:12px;min-width:0;padding:8px 10px;margin:4px 0;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm)}
.membership-columns{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,520px),1fr));gap:16px;align-items:start}.membership-columns > section{min-width:0}.membership-list-header{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin:14px 0 8px}.membership .membership-list-header h3{margin:0}.membership-list-header small{display:block;color:var(--editor-ink-soft);font-weight:400}.membership-count{display:inline-flex;align-items:center;justify-content:center;min-width:23px;padding:2px 6px;border-radius:20px;background:var(--editor-canvas);color:var(--editor-ink-soft);font-size:12px}.membership-row--selected{border-color:var(--editor-selected-border);background:var(--editor-selected)}.membership .membership-details{padding:0 12px 12px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm)}
.membership .membership-name{flex:1 1 320px;min-width:0;margin:0}.membership-actions{display:flex;align-items:center;gap:3px;flex-shrink:0}.membership .visibility-control{display:flex;align-items:center;gap:5px;margin:0 8px 0 0;white-space:nowrap;color:var(--editor-ink-soft)}
.membership .icon-action{width:34px;min-height:34px;margin:0;padding:6px}.icon-action--danger:hover{color:var(--editor-danger)}
.membership details{padding:12px;margin:12px 0;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm)}.membership summary{cursor:pointer;font-weight:600}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
@media(max-width:720px){.membership{padding:16px}.membership-row{align-items:stretch;flex-direction:column;gap:7px}.membership .membership-name{flex:auto}.membership-actions{justify-content:flex-end;flex-wrap:wrap}.membership .visibility-control{margin-right:auto}}
</style>
