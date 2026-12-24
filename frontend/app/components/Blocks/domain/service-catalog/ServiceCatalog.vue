<script setup>
import PaidPriceList from './PaidPriceList.vue'
import PublishedServiceList from './PublishedServiceList.vue'
const props=defineProps({settings:{type:Object,required:true},blockId:String})
const route=useRoute(),router=useRouter(),navigation=inject('pageBlockNavigation',null)
const local=ref({q:'',category:'',location:'',conditions:'',offset:0}),search=ref(''),showPlace=ref(false)
const params=computed(()=>{
  const query=router.currentRoute.value.query
  const raw=navigation?.enabled.value?{q:query.service_q,category:query.service_category,location:query.service_location,offset:query.service_offset,conditions:query.service_conditions}:local.value
  return {conditions:['oms','paid'].includes(raw.conditions)?raw.conditions:'',q:props.settings.searchable===false?'':typeof raw.q==='string'?raw.q.slice(0,200):'',category:props.settings.showCategories===false?'':typeof raw.category==='string'?raw.category.slice(0,100):'',location:typeof raw.location==='string' && /^[0-9a-f]{32}$/.test(raw.location)?raw.location:'',offset:/^\d{1,6}$/.test(String(raw.offset??0))?Math.min(100000,Number(raw.offset||0)):0}
})
watch(()=>params.value.q,value=>search.value=value,{immediate:true})
const {data,error,status,refresh}=await useFetch('/_cms-public/services',{query:params,key:'services-catalog-'+props.blockId,retry:0,immediate:props.settings.source!=='published_service_list'&&!props.settings.priceList})
watch(()=>[props.settings.source,props.settings.priceList],([source,priceList])=>{
  if(source!=='published_service_list'&&!priceList&&status.value==='idle')refresh()
})
const categories=computed(()=>data.value?.categories??[])
const locations=computed(()=>data.value?.locations??[])
const activePlace=computed(()=>locations.value.find(place=>place.id===params.value.location))
watch(()=>params.value.location,()=>{showPlace.value=false})
function select(q,category,offset=0,location=params.value.location,conditions=params.value.conditions){
  showPlace.value=false
  if(!navigation?.enabled.value){local.value={q,category,location,offset,conditions};return}
  const query={...router.currentRoute.value.query};for(const key of ['service_q','service_category','service_location','service_offset','service_conditions'])delete query[key]
  if(q)query.service_q=q;if(category)query.service_category=category;if(location)query.service_location=location;if(offset)query.service_offset=String(offset);if(conditions)query.service_conditions=conditions
  router.push({path:route.path,query,hash:route.hash})
}
</script>
<template>
<template v-if="settings.source === 'published_service_list'">
  <PaidPriceList v-if="settings.showHowTo" how-to-only />
  <PublishedServiceList :settings="settings" :block-id="blockId" />
</template>
<PaidPriceList :settings="settings" :block-id="blockId" v-else-if="settings.priceList === true" />
<template v-else><section class="services-catalog" :aria-busy="status==='pending'">
  <h2 v-if="settings.title">{{ settings.title }}</h2>
  <form v-if="settings.searchable!==false" class="service-search" @submit.prevent="select(search.trim(),params.category)"><label>Поиск услуги<input v-model="search" type="search" maxlength="200" placeholder="Название, сокращение или код" /></label><button type="submit">Найти</button></form>
  <p v-if="status==='pending'" role="status">Загрузка услуг…</p>
  <div v-if="error" role="status"><p>Каталог временно недоступен. Попробуйте загрузить его позже.</p><button type="button" @click="refresh()">Повторить загрузку</button></div>
  <div v-else class="service-layout" :class="{'without-menu':!locations.length&&(settings.showCategories===false||categories.length<2)}">
    <nav v-if="locations.length" class="service-menu" aria-label="Места оказания">
      <button type="button" :aria-current="!params.location?'true':undefined" @click="select(search.trim(),'',0,'')">Все услуги</button>
      <button v-for="place in locations" :key="place.id" type="button" :aria-current="params.location===place.id?'true':undefined" @click="select(search.trim(),'',0,place.id)">{{ place.title }}<small v-if="place.address">{{ place.address }}</small></button>
    </nav>
    <nav v-else-if="settings.showCategories!==false && categories.length>1" class="service-menu" aria-label="Направления услуг">
      <button type="button" :aria-current="!params.category?'true':undefined" @click="select(search.trim(),'')">Все услуги</button>
      <button v-for="category in categories" :key="category.id" type="button" :aria-current="params.category===category.id?'true':undefined" @click="select(search.trim(),category.id)">{{ category.title }}</button>
    </nav>
    <div>
      <label v-if="locations.length" class="mobile-categories">Место оказания
        <select :value="params.location" @change="select(search.trim(),'',0,$event.target.value)">
          <option value="">Все услуги</option>
          <option v-for="place in locations" :key="place.id" :value="place.id">{{ place.title }}{{ place.address ? ' · '+place.address : '' }}</option>
        </select>
      </label>
      <label v-else-if="settings.showCategories!==false && categories.length>1" class="mobile-categories">Направление<select :value="params.category" @change="select(search.trim(),$event.target.value)"><option value="">Все услуги</option><option v-for="category in categories" :key="category.id" :value="category.id">{{ category.title }}</option></select></label>
      <label>Условия оказания
        <select :value="params.conditions" @change="select(search.trim(),params.category,0,params.location,$event.target.value)">
          <option value="">Все услуги</option><option value="oms">По ОМС</option><option value="paid">Платно</option>
        </select>
      </label>
      <button v-if="params.q||params.category||params.location||params.offset||params.conditions" type="button" @click="select('','',0,'','')">Сбросить фильтры</button>
      <template v-if="activePlace">
        <h3>{{ activePlace.title }}</h3>
        <div v-if="activePlace.address || activePlace.hours" class="service-place-actions">
          <button type="button" :aria-pressed="!showPlace" @click="showPlace=false">Услуги</button>
          <button type="button" :aria-pressed="showPlace" @click="showPlace=true">О месте оказания</button>
        </div>
      </template>
      <div v-if="showPlace && activePlace">
        <p v-if="activePlace.address">{{ activePlace.address }}</p>
        <p v-if="activePlace.hours">Часы работы отделения: {{ activePlace.hours }}</p>
      </div>
      <template v-else>
      <p v-if="data" role="status" class="service-count">Найдено: {{ data.total }}</p>
      <p v-if="data && !data.items.length" role="status">{{ params.q||params.category||params.location||params.offset||params.conditions?'По выбранным условиям услуги не найдены. Измените запрос или сбросьте ограничения.':'Информация об услугах готовится к публикации.' }}</p>
      <ul v-if="data?.items.length" class="service-results"><li v-for="service in data.items" :key="service.id"><NuxtLink :to="{path:service.path,query:{service_q:params.q||undefined,service_category:params.category||undefined,service_location:params.location||undefined,service_offset:params.offset?String(params.offset):undefined,service_conditions:params.conditions||undefined}}">{{ service.title }}</NuxtLink><p v-if="service.summary">{{ service.summary }}</p>
        <p v-if="service.conditions==='oms'">По ОМС</p>
        <p v-else-if="service.conditions==='both'">По ОМС и платно</p>
        <p v-else-if="service.conditions==='paid'">Платно</p>
        <div v-if="params.conditions!=='oms' && service.prices?.length" class="service-prices">
          <strong>Стоимость</strong>
          <p v-for="price in service.prices" :key="price.id">{{ price.title }} — {{ price.description }}</p>
        </div>
      </li></ul>
      <p v-if="data?.price_document_url && params.conditions!=='oms'"><a class="price-list-link" :href="data.price_document_url">Утверждённый прейскурант (PDF)</a></p>
      <div class="service-pagination"><button v-if="params.offset" type="button" @click="select(params.q,params.category,Math.max(0,params.offset-50))">Предыдущие</button><button v-if="data?.next_offset!==null && data?.next_offset!==undefined" type="button" @click="select(params.q,params.category,data.next_offset)">Следующие</button></div>
      </template>
    </div>
  </div>
</section></template>
</template>
<style scoped>
.services-catalog{container-type:inline-size;color:var(--brand-graphite,#313b48)}h2{font-size:26px;font-weight:700;margin:0 0 20px}.service-search{display:flex;align-items:end;gap:12px;margin:20px 0}.service-search label{flex:1;max-width:620px}label{display:grid;gap:6px;font-size:14px}input,select{width:100%;min-width:0;padding:11px;border:1px solid var(--brand-gray,#dbe0e8);border-radius:6px;background:white;font:inherit;color:inherit}button{padding:10px 14px;border:1px solid var(--brand-gray,#dbe0e8);border-radius:6px;background:white;color:inherit;font:inherit;cursor:pointer}.service-search button{background:var(--brand-orange,#ff6f15);border-color:var(--brand-orange,#ff6f15);font-weight:600}.service-layout{display:grid;grid-template-columns:250px minmax(0,1fr);gap:28px;align-items:start}.service-layout.without-menu{grid-template-columns:1fr}.service-menu{display:grid;border:1px solid var(--brand-gray,#dbe0e8);border-radius:8px;overflow:hidden}.service-menu button{text-align:left;border:0;border-bottom:1px solid var(--brand-gray,#dbe0e8);border-radius:0;padding:14px}.service-menu button[aria-current=true]{border-left:3px solid var(--brand-orange,#ff6f15);background:#fff4e9;font-weight:600}.service-results{padding:0;list-style:none}.service-results li{padding:20px 0;border-bottom:1px solid var(--brand-gray,#dbe0e8);overflow-wrap:anywhere}.service-results a{color:inherit;font-size:18px;font-weight:600;text-underline-offset:3px}.service-results p{margin:8px 0}.service-count{font-size:13px;color:#5f6b79}.mobile-categories{display:none}.service-pagination{display:flex;gap:12px}:is(button,a,input,select):focus-visible{outline:2px solid var(--brand-orange,#ff6f15);outline-offset:3px}@container(max-width:780px){.service-layout{grid-template-columns:1fr}.service-menu{display:none}.mobile-categories{display:grid}.service-search{align-items:stretch;flex-direction:column}}
.service-results .price-list-link{font-size:14px}.service-prices{margin-top:12px}
.service-menu small{display:block;margin-top:4px}.service-place-actions{display:flex;gap:8px;margin:12px 0}.service-place-actions [aria-pressed=true]{background:#fff4e9;border-color:var(--brand-orange,#ff6f15)}
</style>
