<script setup>
import {apiRequest} from '../../../../api/index.js'
const props=defineProps({section:{type:String,default:'centers'}})
const emit=defineEmits(['edit-page'])
const page=ref(null),doc=ref(null),catalogId=ref(''),entryId=ref(''),error=ref(''),notice=ref(''),busy=ref(false),original=ref(''),sources=ref([]),sharedCenters=ref([]),sourceId=ref(''),sharedCenter=ref('')
function catalogs(nodes){return (nodes??[]).flatMap(b=>[...(b.type==='catalog'?[b]:[]),...catalogs(b.children)])}
const roots=computed(()=>catalogs(doc.value?.blocks))
const catalog=computed(()=>roots.value.find(x=>x.id===catalogId.value)??roots.value[0])
const entries=computed(()=>(catalog.value?.children??[]).filter(x=>x.type==='catalogEntry'))
const entry=computed(()=>entries.value.find(x=>x.id===entryId.value))
const details=computed(()=>(entry.value?.children??[]).filter(x=>x.type==='catalogDetail'))
const dirty=computed(()=>doc.value&&JSON.stringify(doc.value)!==original.value)
defineExpose({hasUnsaved:()=>busy.value||dirty.value})
async function run(fn){busy.value=true;error.value='';notice.value='';try{await fn()}catch(e){error.value=e.message}finally{busy.value=false}}
function load(){return run(async()=>{if(dirty.value)throw Error('Сначала сохраните состав или отмените правки.');const list=await apiRequest('/cms/pages/');const foundPage=list.find(x=>x.draft.draft_path==='/'+props.section+'/');if(!foundPage)throw Error('Страница раздела не найдена.');const content=structuredClone(foundPage.draft.content);page.value=foundPage;doc.value=content;original.value=JSON.stringify(content);catalogId.value=roots.value[0]?.id||'';entryId.value='';sharedCenters.value=(await apiRequest('/cms/medical-centers/')).items;sources.value=sharedCenters.value})}
function save(){return run(async()=>{const response=await apiRequest('/cms/pages/'+page.value.id+'/',{method:'PATCH',body:JSON.stringify({operation_id:crypto.randomUUID(),expected_revision:page.value.draft_revision,changes:{content:doc.value}})});const content=structuredClone(response.draft.content);page.value=response;doc.value=content;original.value=JSON.stringify(content);notice.value='Состав сохранён в черновике страницы. Общий справочник, публикация и меню не изменены.'})}
function add(parent,type,title){parent.children??=[];parent.children.push({id:crypto.randomUUID(),type,name:title,data:{title},style:{},responsive:{},children:[]})}
function move(parent,row,delta){const list=parent.children,index=list.indexOf(row),other=index+delta;if(other>=0&&other<list.length)[list[index],list[other]]=[list[other],list[index]]}
function rename(row,event){row.data.title=event.target.value;row.name=row.data.title}
function remove(parent,row){parent.children=parent.children.filter(x=>x!==row)}
async function chooseSource(kind){await run(async()=>{const path=kind==='center'?'/cms/medical-centers/'+sourceId.value+'/':'/cms/medical-departments/'+sourceId.value+'/';const selected=await apiRequest(path);const children=structuredClone(selected.content?.blocks??[]);function ids(nodes){for(const b of nodes){b.id=crypto.randomUUID();ids(b.children??[])}}ids(children);const parent=kind==='center'?catalog.value:entry.value;if(!parent)throw Error('Выберите запись списка.');parent.children??=[];parent.children.push({id:crypto.randomUUID(),type:kind==='center'?'catalogEntry':'catalogDetail',name:selected.title,data:{title:selected.title,unitSummary:selected.summary,...(selected.hours?{unitHours:selected.hours}:{})},style:{},responsive:{},children});notice.value='Добавлена самостоятельная копия. Общая запись не изменяется.'})}
async function departmentSources(){await run(async()=>{sources.value=sharedCenter.value?(await apiRequest('/cms/medical-centers/'+sharedCenter.value+'/departments/')).items:sharedCenters.value;sourceId.value=''})}
onMounted(load)
</script>
<template><section class="membership"><fieldset :disabled="busy" style="border:0;min-width:0;padding:0">
 <h2>{{section==='centers'?'Состав центров и отделений':'Состав подразделений страницы «Услуги»'}}</h2>
 <p>Здесь меняются состав, названия, порядок и видимость записей в черновике страницы. Тексты, контакты, документы и блоки сотрудников редактируются в конструкторе. Удаление из этого списка не удаляет общую запись справочника.</p>
 <p v-if="error" role="alert">{{error}}</p><p v-if="notice" role="status">{{notice}}</p>
 <button :disabled="busy||dirty" @click="load">Загрузить состав страницы</button>
 <template v-if="catalog">
  <label>Список страницы<select v-model="catalogId"><option v-for="root in roots" :key="root.id" :value="root.id">{{root.data.title||root.name}}</option></select></label>
  <button :disabled="busy" @click="add(catalog,'catalogEntry',section==='centers'?'Новый центр':'Новое подразделение')">{{section==='centers'?'Добавить центр вручную':'Добавить подразделение вручную'}}</button>
  <article v-for="row in entries" :key="row.id"><label>Название<input :value="row.data.title" maxlength="300" @input="rename(row,$event)" /></label><label><input v-model="row.hidden" type="checkbox" /> Убрать из отображения</label>
   <button @click="entryId=row.id">Отделения: {{row.data.title}}</button><button @click="move(catalog,row,-1)">Выше</button><button @click="move(catalog,row,1)">Ниже</button><button @click="remove(catalog,row)">Удалить из чернового списка</button>
  </article>
  <section v-if="entry"><h3>Отделения: {{entry.data.title}}</h3><button @click="add(entry,'catalogDetail','Новое отделение')">Добавить отделение вручную</button>
   <article v-for="row in details" :key="row.id"><label>Название<input :value="row.data.title" maxlength="300" @input="rename(row,$event)" /></label><label><input v-model="row.hidden" type="checkbox" /> Убрать из отображения</label><button @click="move(entry,row,-1)">Выше</button><button @click="move(entry,row,1)">Ниже</button><button @click="remove(entry,row)">Удалить из чернового списка</button></article>
  </section>
  <details><summary>Добавить копию из общего справочника</summary><p>Запись копируется явно. Центры и подразделения не объединяются по названию.</p>
   <label>Центр для выбора отделений<select v-model="sharedCenter" @change="departmentSources"><option value="">Выберите центр</option><option v-for="row in sharedCenters" :key="row.id" :value="row.id">{{row.title}}</option></select></label>
   <label>Запись справочника<select v-model="sourceId"><option value="">Выберите запись</option><option v-for="row in sources" :key="row.id" :value="row.id">{{row.title}}</option></select></label>
   <button :disabled="busy||!sourceId" @click="chooseSource(sharedCenter?'department':'center')">Добавить выбранную копию</button>
  </details>
  <button :disabled="busy||!dirty" @click="save">Сохранить состав в черновике</button><button :disabled="busy||!dirty" @click="doc=JSON.parse(original)">Отменить правки состава</button>
  <button :disabled="busy||dirty" @click="emit('edit-page',page.id)">Открыть содержание в конструкторе</button>
 </template>
</fieldset></section></template>
<style scoped>.membership{display:grid;gap:1rem;padding:1.5rem}article,details{padding:1rem;border:1px solid #dbe5ec;border-radius:8px}label{display:block;margin:.5rem 0}input:not([type=checkbox]),select{display:block;width:100%;max-width:100%;padding:.6rem;font:inherit}button{font:inherit;padding:.5rem;margin:.25rem;cursor:pointer}summary{cursor:pointer}</style>
