<script setup lang="ts">
import { computed, ref, onMounted, watch } from 'vue'
import { apiRequest } from '../../api/index.js'
import { toEditorBlocks } from '../../shared/pageDocument.js'
import { compactUrl } from '../../shared/publicUrls.js'
import { contactLinkOptions } from '../../shared/contactLinkOptions.js'
const props=withDefaults(defineProps<{label?:string}>(),{label:'Ссылка'})
const url=defineModel<string>({required:true})
const emit=defineEmits<{'select-contact':[contact:{url:string;label:string}]}>()
type PageOption={id:string;title:string;path:string;state:'draft'|'published'}
type ContactOption={url:string;label:string;context:string}
const mode=ref(url.value.startsWith('/contacts/#contact-')?'contact':url.value?'manual':'page')
const pages=ref<PageOption[]>([]),error=ref(''),contacts=ref<ContactOption[]>([])
const contactError=ref(''),loading=ref(false),loaded=ref(false),search=ref('')
async function loadPages(){
  error.value=''
  try{pages.value=await apiRequest('/cms/link-options/')}
  catch{pages.value=[];error.value='Не удалось загрузить страницы. Повторите загрузку или введите адрес вручную.'}
}
async function loadContacts(){
  if(loading.value)return
  loading.value=true;contactError.value=''
  try{
    const publication=await $fetch<{content:unknown}>('/_cms-public/page',{query:{path:'/contacts/'},retry:0,timeout:5000})
    contacts.value=contactLinkOptions(toEditorBlocks(publication.content));loaded.value=true
  }catch{contacts.value=[];loaded.value=false;contactError.value='Не удалось загрузить опубликованные контакты. Существующая ссылка сохранена. Попробуйте ещё раз.'}
  finally{loading.value=false}
}
onMounted(()=>{loadPages();if(mode.value==='contact')loadContacts()})
watch(mode,value=>{if(value==='contact'&&!loaded.value)loadContacts()})
const internalPage=computed(()=>pages.value.some(page=>page.path===url.value)?url.value:'')
const chosen=computed(()=>contacts.value.find(contact=>contact.url===compactUrl(url.value)))
const filtered=computed(()=>contacts.value.filter(contact=>(contact.label+' '+contact.context).toLocaleLowerCase('ru').includes(search.value.trim().toLocaleLowerCase('ru'))))
function selectContact(event:Event){
  const contact=contacts.value.find(row=>row.url===(event.target as HTMLSelectElement).value)
  if(contact){url.value=contact.url;emit('select-contact',contact)}
}
</script>
<template>
  <div class="link-picker">
    <label>{{ props.label }}<select v-model="mode"><option value="page">Страница сайта</option><option value="contact">Контакт из раздела «Контакты»</option><option value="manual">Ввести адрес вручную</option></select></label>
    <template v-if="mode==='page'">
      <label>Выберите страницу<select :value="internalPage" @change="url=($event.target as HTMLSelectElement).value"><option value="" disabled>Выберите страницу</option><option v-for="page in pages" :key="page.id" :value="page.path">{{ page.title }}{{ page.state==='draft'?' — черновик':'' }}</option></select></label>
      <p v-if="pages.some(page=>page.path===url && page.state==='draft')" role="status">Черновик станет доступен посетителям после публикации.</p>
      <p v-if="error" role="status">{{ error }}</p><button type="button" @click="loadPages">Обновить страницы</button>
    </template>
    <template v-else-if="mode==='contact'">
      <p>Посетитель перейдёт к выбранной записи. Телефон и адрес на эту страницу не копируются.</p>
      <label v-if="contacts.length">Найти контакт<input v-model="search" type="search" placeholder="Название или адрес подразделения" /></label>
      <label v-if="contacts.length">Выберите контакт<select :value="chosen?.url || ''" @change="selectContact"><option value="" disabled>Выберите запись</option><option v-for="contact in filtered" :key="contact.url" :value="contact.url">{{ contact.label }}{{ contact.context?' · '+contact.context:'' }}</option></select></label>
      <p v-if="chosen" role="status">Выбрано: {{ chosen.label }}.</p>
      <p v-else-if="url && !url.startsWith('/contacts/#contact-')" role="status">Существующая ссылка сохранена. Выберите контакт, чтобы заменить её.</p>
      <p v-if="loading" role="status">Загрузка контактов…</p><p v-else-if="contactError" role="status">{{ contactError }}</p>
      <p v-else-if="loaded && !contacts.length" role="status">В опубликованном разделе пока нет контактов с постоянными ссылками. Сначала подготовьте и опубликуйте справочник на странице «Контакты».</p>
      <p v-else-if="contacts.length && !filtered.length" role="status">Ничего не найдено. Измените запрос.</p>
      <p v-if="loaded && url.startsWith('/contacts/#contact-') && !chosen" role="status">Запись по сохранённой ссылке больше не найдена в публикации. Выберите другую; прежний адрес не изменён.</p>
      <button type="button" :disabled="loading" @click="loadContacts">Обновить контакты</button>
      <small>Доступны только опубликованные записи. Черновики и скрытые контакты не предлагаются.</small>
    </template>
    <label v-else>Адрес<input v-model="url" type="text" inputmode="url" placeholder="/contacts/ или https://…" /></label>
    <button v-if="url" type="button" @click="url=''">Убрать ссылку</button>
  </div>
</template>
<style scoped>
.link-picker {display:grid;gap:8px;min-width:0;font-size:13px;line-height:1.45}
.link-picker label {display:grid;gap:5px;font-weight:600}
.link-picker input,.link-picker select {box-sizing:border-box;width:100%;min-width:0;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;padding:8px;background:var(--editor-surface,white);font:inherit;color:inherit}
.link-picker p {margin:0;font-size:12px}.link-picker small {color:var(--editor-ink-soft,#5f6b79)}
.link-picker button {justify-self:start;font:inherit;font-size:12px;padding:6px 9px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;background:white;color:inherit;cursor:pointer}
.link-picker :is(input,select,button):focus-visible {outline:2px solid var(--editor-accent,#ff6f15);outline-offset:2px}
</style>
