<script setup>
import PublishedServiceList from './PublishedServiceList.vue'

const props=defineProps({howToOnly:Boolean,settings:Object,blockId:String,snapshot:{type:Object,default:null},howTo:{type:Boolean,default:true}})
const q=ref('')
const {data:publication,error}=props.snapshot||props.howToOnly ? {data:computed(()=>props.snapshot),error:ref(null)} : await useFetch('/api/public/paid-services/',{key:'published-paid-services',retry:0})
const {data:contacts}=props.howTo ? await useFetch('/api/public/contact-directory/',{key:'paid-services-public-contact',retry:0}) : {data:ref(null)}
const contact=computed(()=>contacts.value?.blocks?.[0]?.data?.entries?.find(x=>x.inHeader) ?? contacts.value?.blocks?.[0]?.data?.entries?.[0])
const term=computed(()=>q.value.trim().toLocaleLowerCase('ru').replaceAll('ё','е'))
const groups=computed(()=>{
 const result=new Map()
 for(const row of publication.value?.items ?? []){
  if(term.value && ![row.code,row.title,row.group].some(x=>String(x??'').toLocaleLowerCase('ru').replaceAll('ё','е').includes(term.value)))continue
  if(!result.has(row.group))result.set(row.group,[])
  result.get(row.group).push(row)
 }
 return [...result].map(([title,items])=>({title,items}))
})
const money=value=>typeof value==='string' && /^\d+(?:\.\d{1,2})?$/.test(value) && Number.isFinite(Number(value)) ? new Intl.NumberFormat('ru-RU',{style:'currency',currency:'RUB'}).format(Number(value)) : 'Требует сверки'
</script>
<template>
 <section class="paid-list">
  <aside v-if="howTo" class="how-to" aria-label="Как обратиться">
   <h2 class="contact-heading"><UIcon name="i-tabler-phone-call" mode="svg" aria-hidden="true" />Как обратиться</h2>
   <p v-if="contact" class="contact-phone"><strong>{{ contact.name }}</strong><span v-if="contact.phone">{{ contact.phone }}</span></p>
   <NuxtLink class="contact-link" to="/contacts/">Контакты и способы связи <UIcon name="i-tabler-arrow-right" mode="svg" aria-hidden="true" /></NuxtLink>
   <p class="contact-note">Для записи на платную услугу уточните порядок обращения по контактам больницы.</p>
   <details>
    <summary>Обращение во взрослую консультативную поликлинику</summary>
    <p>Направление оформляет врач медицинской организации по месту жительства через электронную регистратуру. Возьмите направление и путёвку, документ, удостоверяющий личность, полис ОМС и результаты обследований.</p>
   </details>
   <details>
    <summary>Обращение в педиатрическое отделение</summary>
    <p>Запись по направлению оформляет врач через электронную регистратуру. Для приёма нужны направление, свидетельство о рождении или паспорт ребёнка, документ законного представителя или доверенность для сопровождающего, полис ОМС и справка об отсутствии контактов с инфекционными больными. Для ребёнка с инвалидностью нужна справка об инвалидности.</p>
   </details>
   <details>
    <summary>Плановая госпитализация в стационар</summary>
    <p>Решение о госпитализации принимают специалисты областной консультативной поликлиники после очной или дистанционной консультации при наличии показаний. Дату госпитализации и список документов уточните в больнице.</p>
   </details>
  </aside>
  <template v-if="!howToOnly">
  <p v-if="error" role="status">Прейскурант временно недоступен.</p>
  <template v-else-if="publication?.available || snapshot">
   <h2>{{ publication.title || 'Прейскурант платных медицинских услуг' }}</h2>
   <p v-if="publication.valid_from">Действует с {{ publication.valid_from }}<span v-if="publication.checked_on"> · Последняя сверка: {{ publication.checked_on }}</span></p>
   <label>Найти по коду или названию<input v-model="q" type="search" maxlength="200" /></label>
   <p role="status">Найдено: {{ groups.reduce((sum,g)=>sum+g.items.length,0) }}</p>
   <details v-for="group in groups" :key="group.title" :open="term ? true : undefined">
    <summary>{{ group.title }} <span>({{ group.items.length }})</span></summary>
    <div class="table-scroll"><table><thead><tr><th scope="col">Код</th><th scope="col">Наименование</th><th scope="col">Стоимость</th></tr></thead>
     <tbody><tr v-for="row in group.items" :key="row.id"><td>{{ row.public_code || row.code }}</td><td>{{ row.title }}</td><td>{{ money(row.amount) }}</td></tr></tbody>
    </table></div>
   </details>
  </template>
  <PublishedServiceList :settings="settings" :block-id="blockId" v-else-if="publication?.available === false" />
  </template>
 </section>
</template>
<style scoped>
.paid-list{display:grid;gap:1rem;min-width:0}.how-to{padding:1.5rem;background:var(--brand-gray-light,#f4f5f7);border-radius:12px}.how-to ul{display:grid;gap:.6rem;padding-left:1.2rem}a{text-decoration:underline}label{display:grid;gap:.5rem}input{font:inherit;padding:.75rem;max-width:100%;border:1px solid #aebccd;border-radius:6px}details{border:1px solid #dbe5ec;border-radius:8px}summary{cursor:pointer;padding:1rem;font-weight:600;overflow-wrap:anywhere}.table-scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:.95rem}th,td{text-align:left;padding:.75rem;border-top:1px solid #dbe5ec;vertical-align:top}td:first-child{white-space:nowrap}td:last-child{white-space:nowrap;text-align:right}td:nth-child(2){min-width:12rem;overflow-wrap:anywhere}

.how-to{display:grid;gap:12px;padding:clamp(16px,2.5vw,28px);border-inline-start:3px solid var(--brand-orange);color:var(--brand-graphite);min-width:0}
.how-to .contact-heading{display:flex;align-items:center;gap:12px;margin:0;font-size:24px;font-weight:700;line-height:1.3}
.contact-heading svg{width:36px;height:36px;padding:8px;box-sizing:border-box;background:#ffe8d6;color:var(--brand-graphite);border-radius:8px;flex:none}
.how-to .contact-phone{display:grid;gap:4px;margin:0}.contact-phone strong{font-size:14px}.contact-phone span{font-size:22px;font-weight:700;overflow-wrap:anywhere}
.how-to .contact-link{display:inline-flex;align-items:center;gap:10px;justify-self:start;background:var(--brand-orange);color:var(--brand-graphite-dark);padding:10px 16px;border-radius:8px;font-weight:600;text-decoration:none;max-width:100%;box-sizing:border-box}.contact-link:hover{background:#ff873d}.contact-link svg{flex:none;width:18px;height:18px}
.how-to .contact-note{margin:0 0 4px;line-height:1.6}
.how-to details{background:var(--brand-white);border-color:var(--brand-gray);min-width:0}.how-to details[open]{border-color:var(--brand-orange)}
.paid-list > details > summary,.how-to summary{display:flex;align-items:center;justify-content:space-between;gap:12px;list-style:none;padding:14px 16px;line-height:1.5}.paid-list summary::-webkit-details-marker{display:none}.paid-list summary::after{content:'';width:9px;height:9px;flex:none;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(-45deg);margin-right:4px;color:var(--brand-orange-dark)}.paid-list details[open]>summary::after{transform:rotate(45deg)}
.how-to details>p{margin:0;padding:14px 16px 18px;border-top:1px solid var(--brand-gray);line-height:1.65;overflow-wrap:anywhere}.how-to summary:hover{background:#fff4e9}.paid-list :is(summary,a,input):focus-visible{outline:2px solid var(--brand-orange);outline-offset:3px}
.paid-list > details > summary{background:var(--brand-gray-light);border-radius:7px}.paid-list > details[open] > summary{background:var(--brand-graphite);color:white;border-radius:7px 7px 0 0}.paid-list > details[open] > summary::after{color:#ff9b59}
</style>
