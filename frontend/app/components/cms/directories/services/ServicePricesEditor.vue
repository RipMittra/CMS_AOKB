<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { createUuid } from '../../../../shared/cryptoCompat.js'
import {ref,watch,computed,onBeforeUnmount} from 'vue'
import {apiRequest} from '../../../../api/index.js'
import PriceWorkspace from './PriceWorkspace.vue'
import ServicePricePicker from './ServicePricePicker.vue'
const props=defineProps({reviewJob:String,modelValue:{type:Array,required:true},variants:{type:Array,required:true},locked:Boolean,management:Boolean,serviceType:{type:String,default:''},nsiId:{type:Number,default:null}})
const emit=defineEmits(['update:modelValue','blocked','changed'])
const busy=ref(false),error=ref(''),options=ref({}),showPicker=ref(false)
useTransportErrorSource(error)
const disabled=computed(()=>props.locked||busy.value)
let sequence=0
async function load(){
  const token=++sequence
  if(props.management)return
  const ids=[...new Set(props.modelValue.map(row=>row.item_id))]
  if(!ids.length){options.value={};busy.value=false;error.value='';return}
  busy.value=true;error.value=''
  try{
    const data=await apiRequest('/cms/service-price-options/?ids='+encodeURIComponent(ids.join(',')))
    if(token===sequence)options.value=Object.fromEntries(data.items.map(row=>[row.id,row]))
  }catch(e){if(token===sequence)error.value=e.message}
  finally{if(token===sequence)busy.value=false}
}
watch(()=>props.modelValue.map(row=>row.item_id).join(','),load,{immediate:true})
watch(busy,v=>{if(!props.management)emit('blocked',v)},{flush:'sync'})
onBeforeUnmount(()=>{sequence++;if(!props.management)emit('blocked',false)})
function add(item){
 if(props.modelValue.some(row=>row.item_id===item.id||options.value[row.item_id]?.position_id===item.position_id)||props.modelValue.length>=100)return
 emit('update:modelValue',[...props.modelValue,{id:createUuid(),revision_id:item.revision_id,item_id:item.id,variant_ids:[]}])
 showPicker.value=false;emit('changed')
}
function remove(index){emit('update:modelValue',props.modelValue.filter((_,i)=>i!==index));emit('changed')}
function applicability(index,id,checked){
 const copy=JSON.parse(JSON.stringify(props.modelValue));const values=copy[index].variant_ids
 copy[index].variant_ids=checked?[...new Set([...values,id])]:values.filter(v=>v!==id)
 emit('update:modelValue',copy);emit('changed')
}
</script>
<template>
  <PriceWorkspace v-if="management" :review-job="reviewJob" :locked="locked" @blocked="emit('blocked',$event)" @changed="emit('changed')"/>
  <section v-else class="service-prices">
    <h3>Стоимость из прейскуранта</h3>
    <p v-if="error" role="alert" class="cms-context-error">{{ error }} <button type="button" @click="load">Повторить</button></p>
    <p v-if="busy" role="status">Загрузка связанных цен…</p>
    <p v-if="!modelValue.length">Ценовые позиции не выбраны.</p>
    <div v-for="(link,index) in modelValue" :key="link.id" class="price-entry">
      <template v-if="options[link.item_id]">
        <strong>{{ options[link.item_id].title }} · {{ options[link.item_id].amount }} ₽{{ options[link.item_id].unit?' / '+options[link.item_id].unit:'' }}</strong>
        <small>{{ options[link.item_id].code }} · {{ options[link.item_id].revision_title }}</small>
        <p v-if="!options[link.item_id].current">Цена не действует — выберите актуальную.</p>
      </template>
      <p v-else>Сохранённая связь с ценовой позицией ({{ link.item_id }}).</p>
      <details v-if="variants.length"><summary>Применимость к вариантам</summary>
        <label v-for="variant in variants" :key="variant.id"><input type="checkbox" :disabled="disabled" :checked="link.variant_ids.includes(variant.id)" @change="applicability(index,variant.id,$event.target.checked)"/>{{ variant.title||'Без названия' }}</label>
        <small>Без отметок цена относится ко всей услуге.</small>
      </details>
      <button type="button" :disabled="disabled" @click="remove(index)">Убрать связь</button>
    </div>
    <button type="button" :disabled="disabled||modelValue.length>=100||(serviceType==='medical'&&!nsiId)" @click="showPicker=!showPicker">{{ showPicker?'Закрыть поиск':'Выбрать цену' }}</button>
    <ServicePricePicker v-if="showPicker" :disabled="disabled" :service-type="serviceType||''" :nsi-id="nsiId" :excluded="modelValue.map(x=>options[x.item_id]?.resolved_item_id||x.item_id)" @select="add"/>
  </section>
</template>
<style scoped>
.price-actions{display:flex;flex-wrap:wrap;gap:8px}.service-prices button.primary{background:var(--editor-accent,#ff6f15);border-color:var(--editor-accent,#ff6f15);font-weight:600}.service-prices h2{font-size:18px;font-weight:600}
.service-prices{display:grid;gap:12px;font-size:14px}fieldset{border:0;padding:0;min-width:0;display:grid;gap:10px}label{display:grid;gap:6px}label:has(input[type=checkbox]){display:flex;align-items:start}input:not([type=checkbox]),select{box-sizing:border-box;width:100%;min-width:0;padding:9px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;font:inherit;background:var(--editor-surface,#fff);color:inherit}.price-entry{border:1px solid var(--editor-border,#dbe0e8);padding:12px;border-radius:6px;display:grid;gap:10px}button{padding:9px 12px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;background:var(--editor-surface,#fff);font:inherit;color:inherit;text-align:left}summary{cursor:pointer;font-weight:600}a{color:inherit;text-decoration:underline}h3{font-size:1rem;margin:0}p{margin:0}button:disabled{opacity:.55}button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:2px solid var(--brand-orange,#ff6f15);outline-offset:3px}
</style>
