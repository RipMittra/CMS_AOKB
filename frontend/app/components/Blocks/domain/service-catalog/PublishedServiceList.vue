<script setup>
import ServiceGroupRows from './ServiceGroupRows.vue'
const props=defineProps({settings:Object,blockId:String})
const query=ref(''),term=ref('')
let timer
watch(query,value=>{
  clearTimeout(timer)
  timer=setTimeout(()=>{term.value=value.trim()},250)
})
onBeforeUnmount(()=>clearTimeout(timer))
const filtered=computed(()=>props.settings?.catalogSelection==='selected'||
  (!props.settings?.catalogSelection&&(props.settings?.catalogCategories?.length||props.settings?.catalogGroups?.length)))
const params=computed(()=>({
  taxonomy:1,q:props.settings?.searchable===false?'':term.value,
  selection:filtered.value?'selected':'all',
  categories:filtered.value?(props.settings?.catalogCategories||[]).join(','):'',
  groups:filtered.value?(props.settings?.catalogGroups||[]).join(','):''
}))
const {data,error,status,refresh}=await useFetch('/api/public/service-catalog/',{
  key:'published-service-catalog-tree-'+(props.blockId||'default'),query:params,retry:0
})
const categoryKey=value=>value.trim().toLocaleLowerCase('ru').replaceAll('ё','е').replace(/[^а-яa-z0-9]/g,'')
const categories=computed(()=>{
  const byCategory=new Map()
  for(const item of data.value?.groups||[]){
    const id=item.group__category_id
    if(!byCategory.has(id))byCategory.set(id,{id,title:item.group__category__title,groups:[]})
    byCategory.get(id).groups.push(item)
  }
  const result=[...byCategory.values()]
  const order=['Медицинские услуги','Клинико-диагностическая лаборатория / Бактериологическая лаборатория','Лечебно-диагностический центр','Областной перинатальный центр','ОСП «Благовещенская центральная районная поликлиника»','Услуги территориального центра медицины катастроф','Немедицинские услуги']
  const ranks=new Map(order.map((title,index)=>[categoryKey(title),index]))
  return result.sort((a,b)=>(ranks.get(categoryKey(a.title))??order.length)-(ranks.get(categoryKey(b.title))??order.length))
})
</script>
<template>
  <section class="published-services">
    <h2>{{settings?.source==='published_service_list'&&settings.title?settings.title:(settings?.catalogTitle||'Список услуг')}}</h2>
    <label v-if="settings?.searchable!==false">Найти услугу
      <input v-model="query" type="search" maxlength="200" placeholder="Название или код">
    </label>
    <p v-if="error" role="status">Не удалось загрузить список. <button type="button" @click="refresh()">Повторить</button></p>
    <p v-else-if="status==='pending'" role="status">Загрузка услуг…</p>
    <p v-else-if="!categories.length" role="status">Услуги не найдены.</p>
    <template v-else>
      <section v-for="category in categories" :key="category.id" class="catalog-category">
        <h3>{{category.title}}</h3>
        <ServiceGroupRows v-for="group in category.groups" :key="[data.snapshot,group.group_id,params.q].join(':')"
          :group="group" :snapshot="data.snapshot" :query="params.q"
          :expanded="!!params.q&&data.groups.length<=5" @changed="refresh()"/>
      </section>
    </template>
  </section>
</template>
<style scoped>
.published-services,.catalog-category{display:grid;grid-template-columns:minmax(0,1fr);gap:16px;min-width:0;color:var(--brand-graphite)}
.catalog-category{gap:10px;margin-top:8px}
.published-services h2,.catalog-category h3{margin:0;line-height:1.35;font-weight:700;overflow-wrap:anywhere}
.published-services h2{font-size:24px}
.catalog-category h3{font-size:clamp(18px,2vw,22px);margin:8px 0}
.published-services label{display:grid;gap:8px;max-width:560px;font-size:14px;font-weight:500}
.published-services input{box-sizing:border-box;width:100%;min-width:0;padding:12px 14px;border:1px solid var(--brand-gray);border-radius:6px;background:white;color:inherit;font:inherit}
.published-services input:focus-visible{outline:2px solid var(--brand-orange);outline-offset:2px}
</style>
