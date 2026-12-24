<script setup>
const props=defineProps({group:Object,snapshot:Number,query:String,expanded:Boolean})
const emit=defineEmits(['changed'])
const items=shallowRef([]),loading=ref(false),failed=ref(false),panel=ref(null)
const money=new Intl.NumberFormat('ru-RU',{style:'currency',currency:'RUB'})
let request
async function load(){
  if(loading.value||!panel.value?.open||items.value.length>=props.group.count)return
  loading.value=true
  failed.value=false
  request=new AbortController()
  try{
    while(panel.value?.open&&items.value.length<props.group.count){
      const page=await $fetch('/api/public/service-catalog/',{
        query:{groups:props.group.group_id,q:props.query,snapshot:props.snapshot,offset:items.value.length},
        signal:request.signal,retry:0
      })
      if(!page.items.length||page.count!==props.group.count)throw new Error('Unexpected group size')
      items.value=items.value.concat(page.items)
    }
  }catch(e){
    if(e.response?.status===409)emit('changed')
    else if(!request.signal.aborted)failed.value=true
  }finally{loading.value=false}
}
onMounted(()=>{if(props.expanded)load()})
onBeforeUnmount(()=>request?.abort())
</script>
<template>
  <details ref="panel" :open="expanded" class="service-group" @toggle="load">
    <summary><span>{{group.group__title}}</span><small :aria-label="'Количество услуг '+group.count">{{group.count}}</small></summary>
    <table v-if="items.length">
      <thead><tr><th scope="col">Код услуги</th><th scope="col">Наименование услуги</th><th scope="col">Цена, ₽</th></tr></thead>
      <tbody><tr v-for="item in items" :key="item.id">
        <td>{{item.code||'—'}}</td><td>{{item.title}}</td>
        <td>{{item.price!=null&&item.price!==''?money.format(Number(item.price)):'—'}}</td>
      </tr></tbody>
    </table>
    <p v-if="loading" role="status">Загрузка услуг…</p>
    <p v-if="failed" role="alert">Не удалось загрузить услуги. <button type="button" @click="load">Повторить</button></p>
  </details>
</template>
<style scoped>
.service-group{min-width:0;border:1px solid var(--brand-gray);border-radius:10px;container-type:inline-size}
summary{display:flex;align-items:center;gap:12px;list-style:none;background:var(--brand-gray-light);border-radius:9px;padding:14px 18px;line-height:1.5;font-weight:600;cursor:pointer}
summary::-webkit-details-marker{display:none}
summary::before{content:'';width:9px;height:9px;flex:none;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(-45deg);color:var(--brand-orange-dark);margin-right:4px}
summary span{flex:1;min-width:0;overflow-wrap:anywhere}
small{font-size:13px;font-variant-numeric:tabular-nums}
[open]>summary{background:var(--brand-graphite);color:white;border-radius:9px 9px 0 0}
[open]>summary::before{transform:rotate(45deg);color:var(--brand-orange)}
details:not([open])>summary:hover{background:#fff4e9}
summary:focus-visible{outline:2px solid var(--brand-orange);outline-offset:2px}
table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.5}
th,td{text-align:left;padding:12px 16px;vertical-align:top;overflow-wrap:anywhere}
th{background:#fff4e9;font-weight:600}
td{border-top:1px solid var(--brand-gray)}
td:first-child{width:20%;font-size:14px}
th:last-child,td:last-child{text-align:right;font-weight:600;white-space:nowrap;font-variant-numeric:tabular-nums}
tr:hover td{background:var(--brand-gray-light)}
p{padding:14px}button{text-decoration:underline}
@container(max-width:600px){
  summary{padding:12px;font-size:14px}
  table,tbody{display:block}
  thead{position:absolute;clip-path:inset(100%);height:1px;overflow:hidden}
  tr{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px;padding:12px;border-top:1px solid var(--brand-gray)}
  td,td:first-child{width:auto;border:0;padding:0}
  td:nth-child(2){grid-column:1/-1;grid-row:1}
  td:first-child{color:var(--text-muted)}
}
</style>
