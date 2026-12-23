<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { ref, watch, onBeforeUnmount } from 'vue'
import { apiRequest } from '../../../../api/index.js'
const props=defineProps({ disabled:Boolean, serviceType:{type:String,default:''}, nsiId:{type:Number,default:null}, excluded:{type:Array,default:()=>[]} })
const emit=defineEmits(['select'])
const q=ref(''), items=ref([]), loading=ref(false), error=ref(''), offset=ref(0), next=ref(null)
useTransportErrorSource(error)
let timer, sequence=0
async function load(start=0){
  const token=++sequence
  loading.value=true;error.value=''
  const params=new URLSearchParams({q:q.value.trim(),limit:'20',offset:String(start)})
  if(props.serviceType)params.set('service_type',props.serviceType)
  if(props.nsiId)params.set('nsi_id',String(props.nsiId))
  try{
    const data=await apiRequest('/cms/service-price-options/?'+params)
    if(token!==sequence)return
    items.value=data.items;offset.value=start;next.value=data.next_offset
  }catch(e){if(token===sequence){error.value=e.message;items.value=[];next.value=null}}
  finally{if(token===sequence)loading.value=false}
}
watch([q,()=>props.serviceType,()=>props.nsiId],()=>{
  clearTimeout(timer);sequence++;loading.value=true;items.value=[];next.value=null
  timer=setTimeout(()=>load(0),200)
},{immediate:true})
onBeforeUnmount(()=>{clearTimeout(timer);sequence++})
</script>
<template>
  <div class="price-picker">
    <label>Поиск в действующем прейскуранте<input v-model="q" :disabled="disabled" type="search" maxlength="200" placeholder="Название или код"/></label>
    <p v-if="loading" role="status">Загрузка…</p>
    <p v-else-if="error" role="alert" class="cms-context-error">{{ error }} <button type="button" @click="load(offset)">Повторить</button></p>
    <p v-else-if="!items.length">Подходящих действующих позиций нет.</p>
    <div v-else class="price-options">
      <button v-for="row in items" :key="row.id" type="button" :disabled="disabled||excluded.includes(row.id)" @click="emit('select',row)">
        <strong>{{ row.title }}</strong><span>{{ row.code }} · {{ row.amount }} ₽{{ row.unit?' / '+row.unit:'' }}</span>
        <small v-if="excluded.includes(row.id)">Уже добавлена</small>
      </button>
    </div>
    <div class="pager"><button type="button" :disabled="disabled||loading||!offset" @click="load(Math.max(0,offset-20))">Назад</button><button type="button" :disabled="disabled||loading||next===null" @click="load(next)">Далее</button></div>
  </div>
</template>
<style scoped>
.price-picker,label,.price-options{display:grid;gap:8px}.price-options{max-height:300px;overflow:auto}.price-options button{display:grid;text-align:left;gap:3px}.pager{display:flex;gap:8px;justify-content:space-between}input,button{box-sizing:border-box;font:inherit;color:inherit;background:var(--editor-surface,#fff);border:1px solid var(--editor-border,#dbe0e8);padding:8px;border-radius:6px}button:disabled{opacity:.55}
</style>
