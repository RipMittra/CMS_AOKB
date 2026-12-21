<script setup>
const query=ref('')
const {data,error}=await useFetch('/api/public/service-catalog/',{key:'published-service-catalog',retry:0})
const categories=computed(()=>{
  const search=query.value.trim().toLocaleLowerCase('ru').replaceAll('ё','е')
  const result=[]
  const byCategory=new Map()
  for(const item of data.value?.items??[]){
    if(search&&!`${item.code} ${item.title} ${item.group} ${item.category}`.toLocaleLowerCase('ru').replaceAll('ё','е').includes(search))continue
    let category=byCategory.get(item.category)
    if(!category){category={title:item.category,groups:[]};byCategory.set(item.category,category);result.push(category)}
    let group=category.groups.at(-1)
    if(!group||group.name!==item.group){group={name:item.group,items:[]};category.groups.push(group)}
    group.items.push(item)
  }
  const order=['Медицинские услуги','Клинико-диагностическая лаборатория / Бактериологическая лаборатория','Лечебно-диагностический центр','Областной перинатальный центр','ОСП «Благовещенская центральная районная поликлиника»','Услуги территориального центра медицины катастроф','Немедицинские услуги']
  return result.sort((a,b)=>order.indexOf(a.title)-order.indexOf(b.title))
})
const money=value=>new Intl.NumberFormat('ru-RU',{style:'currency',currency:'RUB'}).format(Number(value))
</script>

<template>
  <section class="published-services">
    <h2>Список услуг</h2>
    <label>Найти услугу<input v-model="query" type="search" maxlength="200" placeholder="Название или код" /></label>
    <p v-if="error" role="status">Список услуг временно недоступен.</p>
    <p v-else-if="data&&!categories.length" role="status">Услуги не найдены.</p>
    <details v-for="(category,index) in categories" :key="index" :open="query?true:undefined">
      <summary>{{category.title}} <span>({{category.groups.reduce((sum,row)=>sum+row.items.length,0)}})</span></summary>
      <div class="group-content"><section v-for="(group,groupIndex) in category.groups" :key="groupIndex">
        <h3>{{group.name}}</h3>
        <ul><li v-for="item in category.items" :key="item.id"><span><small v-if="item.code">{{item.code}}</small>{{item.title}}</span><strong v-if="item.price">{{money(item.price)}}</strong></li></ul>
      </section></div>
    </details>
  </section>
</template>

<style scoped>
.published-services{display:grid;gap:14px;min-width:0;color:var(--brand-graphite,#313b48)}h2{margin:0;font-size:24px}label{display:grid;gap:6px;max-width:560px;font-size:14px}input{box-sizing:border-box;width:100%;min-width:0;padding:10px;border:1px solid var(--brand-gray,#dbe0e8);border-radius:6px;font:inherit}details{border:1px solid var(--brand-gray,#dbe0e8);border-radius:8px}summary{padding:14px 16px;cursor:pointer;font-weight:600}.group-content{padding:0 16px 16px}h3{margin:16px 0 6px;font-size:17px}ul{list-style:none;padding:0;margin:0}li{display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px solid var(--brand-gray,#dbe0e8)}li span{min-width:0;overflow-wrap:anywhere}li small{display:inline-block;margin-right:8px;color:#667085}li strong{flex:none;white-space:nowrap;font-weight:600}:is(input,summary):focus-visible{outline:2px solid var(--brand-orange,#ff6f15);outline-offset:2px}@media(max-width:600px){li{flex-direction:column;gap:2px}}
</style>
