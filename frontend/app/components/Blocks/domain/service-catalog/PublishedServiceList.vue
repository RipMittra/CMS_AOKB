<script setup>
const query=ref('')
const {data,error}=await useFetch('/api/public/service-catalog/',{key:'published-service-catalog',retry:0})
const searchKey=value=>String(value??'').trim().toLocaleLowerCase('ru').replaceAll('ё','е')
const categoryKey=value=>searchKey(value).replace(/[^а-яa-z0-9]/g,'')
const categories=computed(()=>{
  const search=searchKey(query.value)
  const result=[]
  const byCategory=new Map()
  for(const item of data.value?.items??[]){
    if(search&&!searchKey(`${item.code} ${item.title} ${item.group} ${item.category}`).includes(search))continue
    let category=byCategory.get(item.category)
    if(!category){category={title:item.category,groups:[],byGroup:new Map()};byCategory.set(item.category,category);result.push(category)}
    let group=category.byGroup.get(item.group)
    if(!group){group={name:item.group,items:[]};category.byGroup.set(item.group,group);category.groups.push(group)}
    group.items.push(item)
  }
  const order=['Медицинские услуги','Клинико-диагностическая лаборатория / Бактериологическая лаборатория','Лечебно-диагностический центр','Областной перинатальный центр','ОСП «Благовещенская центральная районная поликлиника»','Услуги территориального центра медицины катастроф','Немедицинские услуги']
  const ranks=new Map(order.map((title,index)=>[categoryKey(title),index]))
  return result.sort((a,b)=>(ranks.get(categoryKey(a.title))??order.length)-(ranks.get(categoryKey(b.title))??order.length))
})
const money=value=>new Intl.NumberFormat('ru-RU',{style:'currency',currency:'RUB'}).format(Number(value))
</script>

<template>
  <section class="published-services">
    <h2>Список услуг</h2>
    <label>Найти услугу<input v-model="query" type="search" maxlength="200" placeholder="Название или код" /></label>
    <p v-if="error" role="status">Список услуг временно недоступен.</p>
    <p v-else-if="data&&!categories.length" role="status">Услуги не найдены.</p>
    <details v-for="category in categories" :key="category.title" :open="query?true:undefined">
      <summary><span class="category-title">{{category.title}}</span><span class="category-count">{{category.groups.reduce((sum,row)=>sum+row.items.length,0)}}</span></summary>
      <div class="group-content"><section v-for="group in category.groups" :key="group.name" class="service-group">
        <h3>{{group.name}}</h3>
        <ul><li v-for="item in group.items" :key="item.id"><span><small v-if="item.code">{{item.code}}</small>{{item.title}}</span><strong v-if="item.price != null && item.price !== ''">{{money(item.price)}}</strong></li></ul>
      </section></div>
    </details>
  </section>
</template>

<style scoped>
.published-services{display:grid;gap:14px;min-width:0;color:var(--brand-graphite,#313b48)}h2{margin:0;font-size:24px}label{display:grid;gap:6px;max-width:560px;font-size:14px}input{box-sizing:border-box;width:100%;min-width:0;padding:10px;border:1px solid var(--brand-gray,#dbe0e8);border-radius:6px;font:inherit}details{border:1px solid var(--brand-gray,#dbe0e8);border-radius:8px}summary{padding:14px 16px;cursor:pointer;font-weight:600}.group-content{padding:0 16px 16px}h3{margin:16px 0 6px;font-size:17px}ul{list-style:none;padding:0;margin:0}li{display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px solid var(--brand-gray,#dbe0e8)}li span{min-width:0;overflow-wrap:anywhere}li small{display:inline-block;margin-right:8px;color:#667085}li strong{flex:none;white-space:nowrap;font-weight:600}:is(input,summary):focus-visible{outline:2px solid var(--brand-orange,#ff6f15);outline-offset:2px}@media(max-width:600px){li{flex-direction:column;gap:2px}}

.published-services{gap:16px}.published-services h2{font-weight:700;line-height:1.3}.published-services label{font-weight:500;gap:8px}.published-services input{padding:12px 14px;background:white;color:inherit}
.published-services details{min-width:0;border-color:var(--brand-gray);border-radius:10px}.published-services summary{display:flex;align-items:center;gap:12px;list-style:none;background:var(--brand-gray-light);border-radius:9px;padding:16px 18px;line-height:1.5}.published-services summary::-webkit-details-marker{display:none}.published-services summary::before{content:'';width:9px;height:9px;flex:none;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(-45deg);color:var(--brand-orange-dark);margin-right:4px}.category-title{flex:1;min-width:0;overflow-wrap:anywhere}.category-count{flex:none;border-radius:20px;padding:3px 10px;background:#e2e7eb;font-size:13px;font-weight:600;font-variant-numeric:tabular-nums}.published-services details[open]>summary{background:var(--brand-graphite);color:white;border-radius:9px 9px 0 0}.published-services details[open]>summary::before{transform:rotate(45deg);color:#ff9b59}.published-services details[open] .category-count{background:#4b5866;color:white}.published-services details:not([open])>summary:hover{background:#fff4e9}
.group-content{display:grid;gap:24px;padding:clamp(12px,2vw,20px)}.service-group{min-width:0}.service-group h3{margin:0 0 8px;padding:12px 14px;border-inline-start:4px solid var(--brand-orange);border-radius:6px;background:#fff2e7;color:var(--brand-graphite);font-size:17px;font-weight:700;line-height:1.45;overflow-wrap:anywhere}.service-group li{padding:12px 8px;align-items:baseline;line-height:1.5}.service-group li:last-child{border-bottom:0}.service-group li small{font-size:13px}.service-group li strong{font-variant-numeric:tabular-nums}.service-group li:hover{background:var(--brand-gray-light)}
@media(max-width:600px){.published-services summary{padding:12px;gap:8px}.service-group li{align-items:flex-start;gap:4px}.service-group li strong{white-space:normal}.service-group li small{display:block;margin:0 0 2px}}
</style>
