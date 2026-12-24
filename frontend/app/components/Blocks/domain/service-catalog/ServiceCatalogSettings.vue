<script setup>
const props=defineProps({settings:{type:Object,required:true}})
const emit=defineEmits(['update-setting','replace-settings'])
const modeName=useId()
const groups=ref([]),failed=ref(false),loading=ref(true),search=ref('')
const categories=computed(()=>{
  const map=new Map()
  for(const g of groups.value){
    const id=g.group__category_id
    if(!map.has(id))map.set(id,{id,title:g.group__category__title,items:[]})
    map.get(id).items.push({id:g.group_id,title:g.group__title})
  }
  return [...map.values()]
})
const key=s=>s.toLocaleLowerCase('ru').replaceAll('ё','е')
const matching=computed(()=>{
  const q=key(search.value.trim())
  return categories.value.map(c=>({...c,visible:key(c.title).includes(q)?c.items:c.items.filter(g=>key(g.title).includes(q))}))
    .filter(c=>c.visible.length)
})
const categoryIds=computed(()=>props.settings.catalogCategories||[])
const groupIds=computed(()=>props.settings.catalogGroups||[])
const mode=computed(()=>props.settings.catalogSelection||(categoryIds.value.length||groupIds.value.length?'selected':'all'))
const catalogue=computed(()=>props.settings.source==='published_service_list')
const legacyPrice=computed(()=>!catalogue.value&&props.settings.priceList===true)
const selected=(c,g)=>categoryIds.value.includes(c.id)||groupIds.value.includes(g.id)
const count=c=>c.items.filter(g=>selected(c,g)).length
const total=computed(()=>categories.value.reduce((sum,c)=>sum+count(c),0))
const missing=computed(()=>categoryIds.value.filter(id=>!categories.value.some(c=>c.id===id)).length+
  groupIds.value.filter(id=>!groups.value.some(g=>g.group_id===id)).length)
const replace=patch=>emit('replace-settings',{...props.settings,...patch})
function toggle(c,group,checked){
  const cats=new Set(categoryIds.value), ids=new Set(groupIds.value)
  if(!group){
    if(checked)cats.add(c.id)
    else cats.delete(c.id)
    for(const item of c.items)ids.delete(item.id)
  }else{
    if(cats.delete(c.id))for(const item of c.items)ids.add(item.id)
    if(checked)ids.add(group.id)
    else ids.delete(group.id)
  }
  replace({catalogSelection:'selected',catalogCategories:[...cats],catalogGroups:[...ids]})
}
async function load(){
  failed.value=false;loading.value=true
  try{groups.value=(await $fetch('/api/public/service-catalog/',{query:{taxonomy:1}})).groups}
  catch{failed.value=true}
  finally{loading.value=false}
}
onMounted(load)
</script>
<template>
  <div class="service-settings">
    <label class="field">Заголовок на странице
      <input :value="legacyPrice?(settings.catalogTitle||'Список услуг'):settings.title" maxlength="300" placeholder="Список услуг" @input="emit('update-setting',legacyPrice?'catalogTitle':'title',$event.target.value)">
    </label>
    <template v-if="catalogue||legacyPrice">
      <label class="choice"><input type="checkbox" :checked="settings.searchable!==false" @change="emit('update-setting','searchable',$event.target.checked)">Показывать поиск</label>
      <label v-if="catalogue" class="choice"><input type="checkbox" :checked="!!settings.showHowTo" @change="emit('update-setting','showHowTo',$event.target.checked)">Показывать «Как обратиться»</label>
      <section v-if="legacyPrice" class="hint">
        <p>Памятка «Как обратиться» включена. Выбор групп применяется к справочнику. Отдельно опубликованный прейскурант имеет приоритет.</p>
        <button type="button" class="editor-button" @click="replace({source:'published_service_list',priceList:false,showHowTo:true,title:settings.catalogTitle||'Список услуг'})">Использовать справочник с памяткой</button>
      </section>
      <fieldset>
        <legend>Какие услуги показывать</legend>
        <label class="choice" :class="{picked:mode==='all'}"><input type="radio" :name="modeName" :checked="mode==='all'" @change="replace({catalogSelection:'all'})">Весь справочник</label>
        <label class="choice" :class="{picked:mode==='selected'}"><input type="radio" :name="modeName" :checked="mode==='selected'" @change="replace({catalogSelection:'selected'})">Выбранные категории и группы</label>
      </fieldset>
      <p v-if="mode==='all'" class="hint">Включены все опубликованные услуги. Новые группы появятся здесь после публикации справочника.</p>
      <template v-else>
        <label class="field">Поиск по списку<input type="search" v-model="search" placeholder="Категория или группа"></label>
        <p v-if="failed">Не удалось загрузить список. <button class="editor-button" type="button" @click="load">Повторить</button></p>
        <p v-else-if="loading">Загрузка групп…</p>
        <p v-else-if="!groups.length">В справочнике нет опубликованных групп.</p>
        <template v-else>
          <div class="selection"><strong>Групп выбрано {{total}} из {{groups.length}}</strong>
            <button type="button" class="editor-button" v-if="total||missing" @click="replace({catalogCategories:[],catalogGroups:[]})">Снять выбор</button>
          </div>
          <p v-if="missing" role="status">В публикации отсутствуют ранее выбранные категории или группы ({{missing}}).</p>
          <p v-if="!total" role="status">Выберите хотя бы одну группу. Пока список пуст.</p>
          <p v-if="!matching.length">Совпадений нет.</p>
          <div class="tree">
            <section v-for="c in matching" :key="c.id" class="branch">
              <input type="checkbox" class="whole" :aria-label="'Вся категория '+c.title"
                :checked="categoryIds.includes(c.id)" :indeterminate.prop="!categoryIds.includes(c.id)&&count(c)>0"
                @change="toggle(c,null,$event.target.checked)">
              <details :open="!!search.trim()">
                <summary><span>{{c.title}}</span><small>{{count(c)}} из {{c.items.length}}</small></summary>
                <label class="choice" v-for="g in c.visible" :key="g.id">
                  <input type="checkbox" :checked="selected(c,g)" @change="toggle(c,g,$event.target.checked)">
                  <span>{{g.title}}</span>
                </label>
              </details>
            </section>
          </div>
          <p class="hint">Галочка у категории включает все её группы, в том числе будущие. Раскройте название для выбора отдельных групп.</p>
        </template>
      </template>
    </template>
    <template v-else>
      <p>Блок показывает отдельно опубликованные карточки услуг.</p>
      <label class="choice"><input type="checkbox" :checked="settings.searchable!==false" @change="emit('update-setting','searchable',$event.target.checked)">Показывать поиск</label>
      <label class="choice"><input type="checkbox" :checked="settings.showCategories!==false" @change="emit('update-setting','showCategories',$event.target.checked)">Показывать направления</label>
      <button type="button" class="editor-button" @click="replace({source:'published_service_list'})">Перейти на справочник услуг</button>
    </template>
    <p class="hint">Выбор сохраняется в черновике этой страницы. Посетители увидят изменения после её публикации.</p>
  </div>
</template>
<style scoped>
.service-settings{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;min-width:0;font:14px/1.45 var(--font-sans);color:var(--editor-ink);overflow-wrap:anywhere}
.service-settings :is(p,label,fieldset,legend){margin:0;min-width:0}
.service-settings fieldset{border:0;padding:0;display:grid;gap:6px}
.service-settings legend{padding:0 0 8px;font-weight:700}
.service-settings .field{display:grid;gap:6px;font-weight:600}
.service-settings .choice{display:flex;align-items:flex-start;gap:9px;cursor:pointer;font-size:14px;font-weight:500;line-height:1.45}
.service-settings input:is([type=checkbox],[type=radio]){flex:none;width:17px;height:17px;margin:2px 0;accent-color:var(--editor-accent)}
.service-settings fieldset .choice,.branch,.hint{padding:10px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm)}
.service-settings .hint{display:grid;gap:8px;font-size:13px;background:var(--editor-canvas)}
.service-settings fieldset .picked,.branch:has(.whole:checked){background:var(--editor-selected);border-color:var(--editor-accent)}
.tree{display:grid;gap:7px;grid-template-columns:minmax(0,1fr)}
.branch{position:relative}
.branch .whole{position:absolute;top:10px;left:10px}
.branch summary{padding-left:26px;font-weight:600;cursor:pointer;line-height:1.45}
.branch small{display:block;color:var(--editor-ink-soft);margin-top:4px}
.branch .choice{border-top:1px solid var(--editor-border);margin-top:8px;padding-top:8px}
.selection{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between}
</style>
