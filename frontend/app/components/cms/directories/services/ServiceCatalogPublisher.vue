<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useConfirmDialog } from "~/composables/useConfirmDialog.js"
const { ask: confirmAction } = useConfirmDialog()
import { useNotificationSource } from "~/composables/useNotifications.js"
import {apiRequest} from '../../../../api/index.js'
import NsiServicePicker from '../nsi/NsiServicePicker.vue'
const state=ref(null),busy=ref(false),error=ref(''),notice=ref(''),query=ref(''),offset=ref(0),editing=ref(null),nsi=ref(null)
useTransportErrorSource(error)
useNotificationSource(notice, "info")
const blank=()=>({id:null,nsi_id:null,code:'',title:'',group:'',category:'',price:''})
async function load(){busy.value=true;error.value='';try{state.value=await apiRequest('/cms/service-catalog/publish/?q='+encodeURIComponent(query.value)+'&offset='+offset.value)}catch(e){error.value=e.message}finally{busy.value=false}}
function edit(item){editing.value={id:item.id,nsi_id:item.nsi_id,code:item.code??'',title:item.title??'',group:item.catalog_group??'',category:item.catalog_category??'',price:item.manual_price??item.amount??''}}
function chooseNsi(item){if(!item)return;nsi.value=item;editing.value={...blank(),nsi_id:item.id,code:item.code,title:item.name}}
async function save(){busy.value=true;error.value='';try{await apiRequest('/cms/service-catalog/publish/',{method:'PATCH',body:JSON.stringify({...editing.value,action:editing.value.id?'update':'create',expected_revision:state.value.revision})});editing.value=null;nsi.value=null;notice.value='Черновик сохранён. Для обновления сайта опубликуйте список.';await load()}catch(e){error.value=e.message}finally{busy.value=false}}
async function remove(){if(!editing.value?.id||!await confirmAction('Удалить услугу из чернового списка?'))return;busy.value=true;error.value='';try{await apiRequest('/cms/service-catalog/publish/',{method:'PATCH',body:JSON.stringify({action:'delete',id:editing.value.id,expected_revision:state.value.revision})});editing.value=null;await load()}catch(e){error.value=e.message}finally{busy.value=false}}
async function publish(){if(!state.value?.count||busy.value)return;busy.value=true;error.value='';notice.value='';try{const result=await apiRequest('/cms/service-catalog/publish/',{method:'POST',body:JSON.stringify({expected_revision:state.value.revision})});notice.value=`Опубликовано ${result.count} услуг; цены показаны у ${result.with_price} однозначно сопоставленных строк.`;await load()}catch(e){error.value=e.message}finally{busy.value=false}}
onMounted(load)
</script>
<template><section class="catalog-publisher">
  <h2>Полный список услуг</h2>
  <p>Редактируйте полный список услуг. Цена вводится вручную и может оставаться пустой. Публикация выполняется отдельно.</p>
  <p v-if="error" role="alert" class="cms-context-error">{{error}}</p>
  <template v-if="state"><div class="catalog-summary"><strong>{{state.count}} услуг</strong><span>{{state.groups.length}} категорий</span><span v-if="state.published_revision===state.revision">Текущий список опубликован</span><span v-else-if="state.published_count">На сайте: {{state.published_count}} услуг из прежнего снимка</span></div>
    <details><summary>Посмотреть категории</summary><ul><li v-for="group in state.groups" :key="group.title">{{group.title}} — {{group.count}}</li></ul></details>
    <div class="catalog-actions"><button type="button" @click="editing=blank();nsi=null">Добавить вручную</button><button type="button" @click="nsi={};editing=null">Выбрать из НСИ</button><button type="button" :disabled="busy||!state.count||state.published_revision===state.revision" @click="publish"><UIcon name="i-tabler-world-upload" aria-hidden="true" /> Опубликовать полный список</button></div>
    <NsiServicePicker v-if="nsi" :model-value="nsi.id?nsi:null" @update:model-value="chooseNsi" />
    <form v-if="editing" class="catalog-form" @submit.prevent="save"><label>Код<input v-model="editing.code" :readonly="!!editing.nsi_id" /></label><label>Название<input v-model="editing.title" :readonly="!!editing.nsi_id" required /></label><label>Категория<input v-model="editing.category" list="catalog-categories" required /><datalist id="catalog-categories"><option v-for="row in state.groups" :key="row.title" :value="row.title" /></datalist></label><label>Группа<input v-model="editing.group" required /></label><label>Цена, ₽ (необязательно)<input v-model="editing.price" type="number" min="0" step="0.01" /></label><div class="catalog-actions"><button type="submit" :disabled="busy">Сохранить</button><button v-if="editing.id" type="button" @click="remove">Удалить</button><button type="button" @click="editing=null">Отмена</button></div></form>
    <form class="catalog-search" @submit.prevent="offset=0;load()"><input v-model="query" type="search" placeholder="Название, код или группа" /><button type="submit">Найти</button></form>
    <p>Найдено: {{state.matching_count}}</p><ul class="catalog-list"><li v-for="item in state.items" :key="item.id"><button type="button" @click="edit(item)">{{item.code}} · {{item.title}} <small>{{item.group}} · {{item.manual_price??item.amount??'Без цены'}}</small></button></li></ul>
    <div class="catalog-actions"><button type="button" :disabled="busy||offset===0" @click="offset=Math.max(0,offset-50);load()">Назад</button><button type="button" :disabled="busy||offset+50>=state.matching_count" @click="offset+=50;load()">Далее</button></div>
  </template>
</section></template>
<style scoped>.catalog-publisher{padding:16px 24px;display:grid;gap:12px;min-width:0;color:var(--editor-ink)}h2,p{margin:0}.catalog-summary,.catalog-actions{display:flex;flex-wrap:wrap;gap:8px 18px;padding:12px;border:1px solid var(--editor-border);border-radius:8px}.catalog-form{display:grid;gap:10px;max-width:760px;padding:14px;border:1px solid var(--editor-border);border-radius:8px}.catalog-form label{display:grid;gap:4px}.catalog-form input,.catalog-search input{width:100%;min-width:0;box-sizing:border-box;padding:9px;border:1px solid var(--editor-border);border-radius:6px;font:inherit}.catalog-search{display:flex;gap:8px}.catalog-search input{flex:1}.catalog-list{list-style:none;padding:0;margin:0}.catalog-list li{border-bottom:1px solid var(--editor-border)}.catalog-list li button{width:100%;text-align:left}.catalog-list small{display:block;color:var(--editor-ink-soft)}details{border:1px solid var(--editor-border);border-radius:8px;padding:12px}summary{cursor:pointer}button{justify-self:start;padding:9px 14px;border:1px solid var(--editor-border);border-radius:6px;background:white;color:var(--editor-ink);font:inherit;cursor:pointer}button:disabled{opacity:.5;cursor:default}@media(max-width:700px){.catalog-publisher{padding:12px}.catalog-search{flex-wrap:wrap}}</style>
