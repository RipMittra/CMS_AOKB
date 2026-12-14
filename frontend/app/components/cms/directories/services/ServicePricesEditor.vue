<script setup>
import {ref,onMounted,computed,watch} from 'vue'
import {apiRequest} from '../../../../api/index.js'
const props=defineProps({modelValue:{type:Array,required:true},variants:{type:Array,required:true},locked:Boolean,management:Boolean})
const emit=defineEmits(['update:modelValue','blocked','changed'])
const clone=value=>JSON.parse(JSON.stringify(value))
const revisions=ref([]),offset=ref(0),busy=ref(false),error=ref(''),notice=ref(''),pending=ref(null),selected=ref('')
const title=ref(''),source=ref(''),from=ref(''),until=ref(''),verified=ref(false)
const editing=ref(false),reviewId=ref(''),query=ref('')
const blankItem=()=>({id:crypto.randomUUID(),title:'',code:'',amount:'',unit:''})
const entries=ref([blankItem()])
watch(()=>busy.value||Boolean(pending.value)||(props.management && editing.value),value=>emit('blocked',value),{flush:'sync'})
const disabled=computed(()=>props.locked||busy.value||Boolean(pending.value))
const options=computed(()=>revisions.value.flatMap(revision=>revision.items.map(item=>({...item,revision}))))
const availablePrices=computed(()=>{
  const term=query.value.trim().toLocaleLowerCase('ru')
  return options.value.filter(item=>item.revision.current &&
    !props.modelValue.some(link=>link.item_id===item.id) &&
    [item.title,item.code].some(value=>value.toLocaleLowerCase('ru').includes(term)))
})
const review=computed(()=>revisions.value.find(row=>row.id===reviewId.value))
const formatDate=value=>value.split('-').reverse().join('.')
function begin(row){
  reviewId.value=''
  verified.value=false
  title.value=row?.title ? row.title.slice(0,287)+' — обновление' : ''
  source.value=row?.source_url ?? ''
  from.value=''
  until.value=''
  entries.value=row ? row.items.map(item=>({...item,id:crypto.randomUUID()})) : [blankItem()]
  editing.value=true
}
function openReview(row){
  editing.value=false
  reviewId.value=row.id
  verified.value=false
}
function merge(rows){const map=new Map(revisions.value.map(row=>[row.id,row]));for(const row of rows)map.set(row.id,row);revisions.value=[...map.values()]}
async function load(more=false){busy.value=true;error.value='';try{
 const data=await apiRequest('/cms/price-revisions/?offset='+(more?offset.value:0));merge(data.items);offset.value=data.next_offset
 const missing=[...new Set(props.modelValue.map(row=>row.revision_id))].filter(id=>!revisions.value.some(row=>row.id===id))
 for(const id of missing)merge([await apiRequest('/cms/price-revisions/'+id+'/')])
}catch(e){error.value=e.message}finally{busy.value=false}}
function addLink(){const item=availablePrices.value.find(row=>row.id===selected.value);if(!item)return
 emit('update:modelValue',[...props.modelValue,{id:crypto.randomUUID(),revision_id:item.revision.id,item_id:item.id,variant_ids:[]}]);selected.value=''}
function describe(link){const item=options.value.find(row=>row.id===link.item_id&&row.revision.id===link.revision_id);return item?`${item.title} — ${item.amount} ₽${item.unit ? ' / '+item.unit : ''} · ${item.revision.title}${item.revision.current?'':' · требуется проверка периода или подтверждения'}`:'Позиция временно недоступна. Обновите список прейскурантов.'}
function remove(index){emit('update:modelValue',props.modelValue.filter((_,i)=>i!==index))}
function applicability(index,id,checked){const copy=clone(props.modelValue);const values=copy[index].variant_ids;copy[index].variant_ids=checked?[...new Set([...values,id])]:values.filter(v=>v!==id);emit('update:modelValue',copy)}
async function send(request){if(props.locked||busy.value)return;busy.value=true;error.value=''
 try{pending.value=request;const data=await apiRequest(request.endpoint,{method:'POST',body:JSON.stringify(request.body)});merge([data]);emit('changed');pending.value=null;openReview(data);notice.value=request.confirm?'Прейскурант подтверждён. Когда наступит дата начала действия, цены можно выбрать в карточке услуги.':'Прейскурант сохранён. Сверьте позиции с документом и подтвердите список.'}
 catch(e){error.value=e.message;if(e.status&&e.status<500&&![401,403].includes(e.status)&&e.code!=='operation_in_progress')pending.value=null}
 finally{busy.value=false}}
function create(){if(!title.value.trim()||!source.value.trim() ){error.value='Заполните название и официальный источник.';return}
 if(from.value && until.value && until.value<from.value){error.value='Дата окончания должна быть не раньше начала действия.';return}
 const items=entries.value.map(item=>({...item,amount:item.amount.trim().replace(',','.') }))
 if(items.some(item=>!item.title.trim()||!/^\d{1,10}(?:\.\d{1,2})?$/.test(item.amount))){error.value='Укажите название и цену каждой позиции. Например, 1900 или 1900,50.';return}
 send({endpoint:'/cms/price-revisions/',body:{operation_id:crypto.randomUUID(),client_id:crypto.randomUUID(),title:title.value.trim(),source_url:source.value.trim(),valid_from:from.value||null,valid_until:until.value||null,items}})}
function confirm(row){send({confirm:true,endpoint:'/cms/price-revisions/'+row.id+'/confirm/',body:{operation_id:crypto.randomUUID(),verified:true}})}
onMounted(()=>load())
</script>
<template><section class="service-prices">
 <p v-if="!management">Выберите действующую цену. Пациенты увидят её после публикации услуги.</p>
 <p v-if="error" role="alert">{{ error }}</p><p v-if="notice" role="status">{{ notice }}</p>
 <button v-if="pending" type="button" :disabled="busy||locked" @click="send(pending)">Повторить тот же запрос прейскуранта</button>
 <div v-if="!editing && !review" class="price-actions">
  <button v-if="management" type="button" class="primary" :disabled="disabled" @click="begin()">Добавить прейскурант</button>
  <button type="button" :disabled="disabled" @click="load()">Обновить список</button>
 </div>
 <p v-if="busy" role="status">Загрузка…</p>
 <fieldset v-if="!management" :disabled="disabled">
  <label>Найти цену по названию или коду<input v-model="query" type="search" maxlength="200" @input="selected=''" /></label>
  <label>Действующие цены<select v-model="selected"><option value="">Выберите цену</option><option v-for="item in availablePrices" :key="item.id" :value="item.id">{{ item.title }} · {{ item.amount }} ₽{{ item.unit ? ' / '+item.unit : '' }} · {{ item.revision.title }}</option></select></label>
  <p v-if="!busy && !availablePrices.length">В загруженных прейскурантах нет подходящих действующих цен.</p>
  <button type="button" :disabled="!selected||modelValue.length>=100" @click="addLink">Добавить цену к услуге</button>
  <div v-for="(link,index) in modelValue" :key="link.id" class="price-entry"><p>{{ describe(link) }}</p>
   <fieldset v-if="variants.length"><legend>Для каких вариантов</legend><p>Без отметок цена относится ко всей услуге.</p><label v-for="variant in variants" :key="variant.id"><input type="checkbox" :checked="link.variant_ids.includes(variant.id)" @change="applicability(index,variant.id,$event.target.checked)" />{{ variant.title||'Вариант без названия' }}</label></fieldset>
   <button type="button" @click="remove(index)">Убрать цену из услуги</button>
  </div>
 </fieldset>
 <section v-if="management && editing">
  <h2>Новый прейскурант</h2>
  <p>Перенесите названия, суммы и единицы из официального прейскуранта. Дату начала берите из документа или приказа об утверждении. Без даты список сохраняется на сверку.</p>
  <fieldset :disabled="disabled">
   <label>Название редакции<input v-model="title" maxlength="300" /></label><label>Официальный источник<input v-model="source" type="url" maxlength="2048" /></label>
   <label>Дата начала действия, если указана в документе<input v-model="from" type="date" /></label><label>Дата окончания, если указана в документе<input v-model="until" type="date" /></label>
   <div v-for="(item,index) in entries" :key="item.id" class="price-entry"><label>Наименование<input v-model="item.title" maxlength="500" /></label><label>Код, если указан<input v-model="item.code" maxlength="100" /></label><label>Цена в рублях<input v-model="item.amount" inputmode="decimal" placeholder="1900.00" /></label><label>Единица, если указана в прейскуранте<input v-model="item.unit" maxlength="100" /></label><button v-if="entries.length>1" type="button" @click="entries.splice(index,1)">Убрать позицию</button></div>
   <button type="button" :disabled="entries.length>=100" @click="entries.push(blankItem())">Добавить строку</button>
   <button type="button" class="primary" @click="create">Сохранить и сверить</button>
   <button type="button" @click="editing=false">Отменить заполнение</button>
  </fieldset>
 </section>
 <article v-if="management && review" class="price-entry">
  <h2>{{ review.title }}</h2>
  <p v-if="review.valid_from">Дата начала: {{ formatDate(review.valid_from) }}{{ review.valid_until ? ' по '+formatDate(review.valid_until) : '' }}</p>
  <p v-else>Дата начала действия пока не указана. Для подтверждения создайте обновление списка и укажите дату из документа.</p>
  <a :href="review.source_url" target="_blank" rel="noopener noreferrer">Открыть официальный документ</a>
  <ul><li v-for="item in review.items" :key="item.id">{{ item.title }} — {{ item.amount }} ₽{{ item.unit ? ' / '+item.unit : '' }}<span v-if="item.code"> · {{ item.code }}</span></li></ul>
  <template v-if="!review.confirmed && review.valid_from">
   <label><input v-model="verified" type="checkbox" :disabled="disabled" />Названия, суммы, единицы и срок действия сверены с документом</label>
   <button type="button" class="primary" :disabled="disabled||!verified" @click="confirm(review)">Подтвердить цены</button>
  </template>
  <div class="price-actions">
   <button type="button" :disabled="disabled" @click="begin(review)">Создать обновление на основе этого списка</button>
   <button type="button" :disabled="disabled" @click="reviewId=''">К списку прейскурантов</button>
  </div>
 </article>
 <template v-if="management && !editing && !review">
  <p v-if="!busy && !revisions.length">Прейскурантов пока нет.</p>
  <article v-for="row in revisions" :key="row.id" class="price-entry">
   <h3>{{ row.title }}</h3>
   <p>{{ row.current ? 'Действует' : row.confirmed ? 'Вне срока действия' : 'Ожидает проверки' }} · позиций: {{ row.items.length }}</p>
   <button type="button" :disabled="disabled" @click="openReview(row)">{{ row.confirmed ? 'Посмотреть цены' : 'Сверить и подтвердить' }}</button>
  </article>
 </template>
 <button v-if="!editing && !review && offset!==null" type="button" :disabled="disabled" @click="load(true)">Показать ещё прейскуранты</button>
</section></template>
<style scoped>
.price-actions{display:flex;flex-wrap:wrap;gap:8px}.service-prices button.primary{background:var(--editor-accent,#ff6f15);border-color:var(--editor-accent,#ff6f15);font-weight:600}.service-prices h2{font-size:18px;font-weight:600}
.service-prices{display:grid;gap:12px;font-size:14px}fieldset{border:0;padding:0;min-width:0;display:grid;gap:10px}label{display:grid;gap:6px}label:has(input[type=checkbox]){display:flex;align-items:start}input:not([type=checkbox]),select{box-sizing:border-box;width:100%;min-width:0;padding:9px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;font:inherit;background:var(--editor-surface,#fff);color:inherit}.price-entry{border:1px solid var(--editor-border,#dbe0e8);padding:12px;border-radius:6px;display:grid;gap:10px}button{padding:9px 12px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;background:var(--editor-surface,#fff);font:inherit;color:inherit;text-align:left}summary{cursor:pointer;font-weight:600}a{color:inherit;text-decoration:underline}h3{font-size:1rem;margin:0}p{margin:0}button:disabled{opacity:.55}button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:2px solid var(--brand-orange,#ff6f15);outline-offset:3px}
</style>
