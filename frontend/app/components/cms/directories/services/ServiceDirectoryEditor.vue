<script setup>
import {computed,ref,watch,onMounted,onBeforeUnmount} from 'vue'
import {apiRequest} from '../../../../api/index.js'
import {toEditorBlocks,writeDocument} from '../../../../shared/pageDocument.js'
import {serviceDraftRequest} from '../../../../shared/serviceDraftRequests.js'
import RichTextEditor from '../../../ui/RichTextEditor.vue'
import PageRenderer from '../../../rendering/PageRenderer.vue'
import ServicePricesEditor from './ServicePricesEditor.vue'
import EmployeeDirectoryPicker from '../employees/EmployeeDirectoryPicker.vue'
import {resolveRichText} from '../../../../utils/sanitize'
const emit=defineEmits(['close'])
const clone=value=>JSON.parse(JSON.stringify(value))
const list=ref([]),categories=ref([]),query=ref(''),hasMore=ref(false),form=ref(null),blocks=ref([]),id=ref(null),revision=ref(null),baseline=ref('')
const busy=ref(false),notice=ref(''),error=ref(''),group=ref('Основное'),pending=ref(null),conflict=ref(false),serverCopy=ref(null),discardAction=ref(null)
const publication=ref(null),publicationPending=ref(null),publicationReviewed=ref(false)
const pricesBlocked=ref(false),confirmRemoval=ref(false)
watch([id,group],()=>{confirmRemoval.value=false})
const newCategory=ref(''),categoryPending=ref(null)
const links=ref({contacts:[],departments:[]}),linkError=ref(''),readiness=ref(null),showPreview=ref(false)
const groups=['Основное','Варианты и места','Подготовка','Описание','Условия','Стоимость','Источники','Проверка']
const statusFilter=ref('')
const statusLabels={
  draft:'Черновик',
  published:'На сайте',
  changes:'На сайте · есть правки',
  unpublished:'Снята с сайта',
}
const currentStatus=computed(()=>{
  if(!publication.value)return 'draft'
  if(!publication.value.active)return 'unpublished'
  return publication.value.source_revision===revision.value ? 'published' : 'changes'
})
let listRequest=0
const fingerprint=computed(()=>form.value?JSON.stringify({form:form.value,blocks:blocks.value}):'')
watch(fingerprint,()=>{readiness.value=null;publicationReviewed.value=false;showPreview.value=false},{flush:'sync'})
const previewBlocks=computed(()=>readiness.value?toEditorBlocks(readiness.value.preview):[])
const staffBlockId='service-employee-cards'
const staffBlock=computed(()=>blocks.value.find(block=>block.id===staffBlockId && block.type==='employees'))
const staffItems=computed(()=>staffBlock.value?.settings.items ?? [])
function addStaffMember(employee){
  if(staffItems.value.some(item=>item.id===employee.id))return
  if(staffBlock.value){
    staffBlock.value.settings.items.push(employee)
    return
  }
  blocks.value.push({id:staffBlockId,type:'employees',name:'Кто оказывает услугу',settings:{title:'Кто оказывает услугу',items:[employee]}})
}
function removeStaffMember(id){
  const remaining=staffItems.value.filter(item=>item.id!==id)
  if(remaining.length)staffBlock.value.settings.items=remaining
  else blocks.value=blocks.value.filter(block=>block!==staffBlock.value)
}
const dirty=computed(()=>fingerprint.value!==baseline.value||Boolean(newCategory.value.trim()))
const locked=computed(()=>Boolean(publicationPending.value)||pricesBlocked.value||busy.value||Boolean(pending.value)||Boolean(categoryPending.value))
const publicationIssues=computed(()=>readiness.value?.checks.filter(row=>!row.ok)||[])
async function loadLinks(){
  linkError.value='';readiness.value=null;showPreview.value=false
  try{links.value=await apiRequest('/cms/service-link-options/')}catch{linkError.value='Не удалось загрузить опубликованные подразделения и контакты. Существующие связи сохранены.'}
}
function sameReference(a,b){return Boolean(a&&b&&a.page_path===b.page_path&&a.publication_version===b.publication_version&&a.block_id===b.block_id&&a.entry_id===b.entry_id)}
function contactIndex(place){return links.value.contacts.findIndex(row=>sameReference(row.reference,place.contact_ref))}
function selectContact(place,value){const row=links.value.contacts[Number(value)];if(value==='')place.contact_ref=null;else if(row)place.contact_ref=clone(row.reference)}
function selectDepartment(place){const row=links.value.departments.find(row=>row.id===place.department_id);if(row&&!place.unit_label.trim())place.unit_label=row.title}
async function checkReadiness(){
  if(!id.value||dirty.value||locked.value||conflict.value)return
  busy.value=true;error.value='';publicationReviewed.value=false;readiness.value=null;showPreview.value=false
  try{const data=await apiRequest('/cms/services/'+id.value+'/readiness/');if(data.draft_revision!==revision.value){conflict.value=true;error.value='Черновик изменён другим сотрудником. Получите серверную версию для сравнения.'}else readiness.value=data}catch(e){error.value=e.message}finally{busy.value=false}
}
async function openPublication(){
  group.value='Проверка'
  if(!readiness.value)await checkReadiness()
  if(readiness.value)showPreview.value=true
}
function checkLabel(code){if(code==='prices')return 'Действующие цены выбраны';if(code==='price_coverage')return 'Стоимость указана для всех вариантов';if(code.startsWith('price_'))return 'Цена '+code.split('_')[1]+' проверена';if(code==='instructions')return 'Сведения о подготовке добавлены';if(code==='instruction_coverage')return 'Подготовка указана для всех вариантов';if(code.startsWith('instruction_'))return 'Инструкция '+code.split('_')[1]+' проверена';return ({summary:'Краткое описание заполнено',category:'Направление выбрано',conditions:'Условия указаны',referral:'Необходимость направления указана',description:'Описание заполнено',description_blocks:'Состав блоков подходит',heading:'Уровни заголовков подходят',sources:'Есть отметка проверки источника',locations:'Место оказания указано',path:'Адрес свободен в CMS',service_path:'Адрес не занят другой услугой'})[code]||(code.startsWith('contact_')?'Контакт места '+code.split('_')[1]+' актуален':code.startsWith('department_')?'Подразделение места '+code.split('_')[1]+' опубликовано':'Адрес места '+code.split('_')[1]+' указан')}
function preventPreviewNavigation(event){if(event.target.closest('a'))event.preventDefault()}
async function loadList(){
  const request=++listRequest
  const data=await apiRequest('/cms/services/?q='+encodeURIComponent(query.value.trim())+'&limit=100&publication_state='+statusFilter.value)
  if(request!==listRequest)return
  list.value=data.items;hasMore.value=data.has_more
}
function hydrate(data){publication.value=data.publication;publicationReviewed.value=false;readiness.value=null;showPreview.value=false;id.value=data.id;revision.value=data.draft_revision;form.value=clone(data.draft);blocks.value=toEditorBlocks(data.draft.content);baseline.value=fingerprint.value;conflict.value=false;serverCopy.value=null}
async function guardedLoad(target){
  busy.value=true;error.value=''
  try{if(target){hydrate(await apiRequest('/cms/services/'+target+'/'))}else{
    publication.value=null;publicationReviewed.value=false;id.value=null;revision.value=null;form.value={title:'',official_title:'',summary:'',search_aliases:[],category_ids:[],content:{schemaVersion:2,blocks:[]},conditions:'unknown',referral_required:null,age_note:'',required_documents:'',variants:[],locations:[],instructions:[],price_links:[],sources:[],review_note:''};blocks.value=[];baseline.value=fingerprint.value;conflict.value=false;serverCopy.value=null
  }readiness.value=null;showPreview.value=false;newCategory.value='';group.value='Основное';notice.value=''}catch(e){error.value=e.message}finally{busy.value=false}
}
function withDiscard(action){if(locked.value)return;if(dirty.value){discardAction.value=action}else action()}
function discardAndContinue(){const action=discardAction.value;discardAction.value=null;if(action)action()}
function requestClose(){withDiscard(()=>{form.value=null;blocks.value=[];newCategory.value='';baseline.value='';emit('close')})}
defineExpose({requestClose,hasUnsaved:()=>dirty.value||Boolean(pending.value)||Boolean(categoryPending.value)||Boolean(publicationPending.value)})
async function createCategory(){
  if(busy.value||!form.value)return
  error.value=''
  const existing=categories.value.find(row=>row.title.trim().toLocaleLowerCase('ru')===newCategory.value.trim().toLocaleLowerCase('ru'))
  if(!categoryPending.value && form.value.category_ids.length>=10 && (!existing || !form.value.category_ids.includes(existing.id))){error.value='Уже выбрано десять направлений. Сначала снимите лишнюю отметку.';return}
  if(!categoryPending.value && existing){form.value.category_ids=[...new Set([...form.value.category_ids,existing.id])];newCategory.value='';notice.value='Выбрано уже существующее направление. Сохраните услугу, чтобы закрепить выбор.';return}
  if(!categoryPending.value){if(!newCategory.value.trim()){error.value='Укажите название направления.';return}const client=crypto.randomUUID();categoryPending.value={operation_id:crypto.randomUUID(),client_id:client,title:newCategory.value.trim(),slug:'category-'+client}}
  busy.value=true
  try{
    const category=await apiRequest('/cms/service-categories/',{method:'POST',body:JSON.stringify(categoryPending.value)})
    if(!categories.value.some(row=>row.id===category.id))categories.value.push(category)
    form.value.category_ids=[...new Set([...form.value.category_ids,category.id])];newCategory.value='';categoryPending.value=null
    notice.value='Направление создано в общем справочнике. Чтобы закрепить выбор, сохраните черновик услуги. Публичный сайт не изменился.'
  }catch(e){if(e.status&&e.status<500){categoryPending.value=null;error.value=e.message}else error.value='Результат создания направления неизвестен. Повторите тот же запрос кнопкой ниже.'}
  finally{busy.value=false}
}
function addText(){blocks.value.push({id:crypto.randomUUID(),type:'text',name:'Описание услуги',settings:{title:'',descriptionHtml:'<p></p>'}})}
function clearInstructionChecks(){for(const instruction of form.value.instructions)instruction.checked_at=null}
function addVariant(){if(form.value.variants.length<20){clearInstructionChecks();form.value.variants.push({id:crypto.randomUUID(),title:'',summary:''})}}
function removeVariant(index){const removed=form.value.variants[index].id;if([...form.value.instructions,...form.value.price_links].some(row=>row.variant_ids.includes(removed))){error.value='Сначала измените применимость инструкций и цен, использующих этот вариант.';return}clearInstructionChecks();form.value.variants.splice(index,1);for(const place of form.value.locations)place.variant_ids=place.variant_ids.filter(value=>value!==removed)}
function addInstruction(){if(form.value.instructions.length<20)form.value.instructions.push({id:crypto.randomUUID(),title:'',url:'',summary:'',variant_ids:[],checked_at:null})}
function addLocation(){if(form.value.locations.length<20)form.value.locations.push({id:crypto.randomUUID(),department_id:null,unit_label:'',address:'',room:'',opening_hours:'',appointment_hours:'',variant_ids:[],contact_ref:null,sources:[]})}
function addSource(){if(form.value.sources.length<20)form.value.sources.push({url:'',checked_at:null,note:''})}
async function changePublication(publish){
  if(busy.value||pricesBlocked.value)return
  if(!publicationPending.value){
    if(dirty.value||!id.value||locked.value)return
    if(publish&&(!readiness.value?.checks_passed||!publicationReviewed.value||!showPreview.value))return
    publicationPending.value={endpoint:'/cms/services/'+id.value+(publish?'/publish/':'/unpublish/'),body:{operation_id:crypto.randomUUID(),expected_publication_version:publication.value?.version||0,...(publish?{expected_revision:revision.value,review_fingerprint:readiness.value.review_fingerprint}:{})}}
  }
  busy.value=true;error.value=''
  try{const request=publicationPending.value;const data=await apiRequest(request.endpoint,{method:'POST',body:JSON.stringify(request.body)});hydrate(data);publicationPending.value=null;notice.value=data.publication?.active?'Услуга опубликована.':'Услуга снята с публикации.'
    try{await loadList()}catch{notice.value+=' Обновите список, чтобы увидеть новый статус.'}
  }
  catch(e){error.value=e.message;if(e.status&&e.status<500&&![401,403].includes(e.status)&&e.code!=='operation_in_progress'){publicationPending.value=null;readiness.value=null;publicationReviewed.value=false}}
  finally{busy.value=false}
}
async function save(){
  if(busy.value||!form.value||conflict.value||categoryPending.value)return
  error.value='';notice.value=''
  if(newCategory.value.trim()){error.value='Сначала создайте направление или очистите его название.';return}
  try{
    if(!pending.value){const draft=clone(form.value);draft.content=writeDocument(blocks.value);pending.value=serviceDraftRequest(id.value,revision.value,draft)}
    busy.value=true
    const operation=pending.value
    const data=await apiRequest(operation.endpoint,{method:operation.method,body:JSON.stringify(operation.body)})
    hydrate(data);pending.value=null;notice.value='Черновик услуги сохранён на сервере. Публичный каталог и страница раздела не изменились.'
    try{await loadList()}catch{notice.value+=' Список не обновился; сохранение выполнено.'}
  }catch(e){
    error.value=e.message
    if(e.status && e.status<500){pending.value=null;if(e.status===409 && e.code==='revision_conflict')conflict.value=true}
    else if(pending.value)error.value='Результат сохранения неизвестен. Повторите тот же запрос кнопкой ниже; поля временно заблокированы.'
  }finally{busy.value=false}
}
async function getServerCopy(){if(!id.value||busy.value)return;busy.value=true;try{serverCopy.value=await apiRequest('/cms/services/'+id.value+'/')}catch(e){error.value=e.message}finally{busy.value=false}}
function unload(event){if(dirty.value||pending.value||categoryPending.value){event.preventDefault();event.returnValue=''}}
onMounted(async()=>{window.addEventListener('beforeunload',unload);busy.value=true;try{await loadList();categories.value=(await apiRequest('/cms/service-categories/')).items}catch(e){error.value=e.message}finally{busy.value=false}await loadLinks()})
onBeforeUnmount(()=>window.removeEventListener('beforeunload',unload))
</script>
<template><section class="service-editor" aria-label="Справочник услуг">
  <header><div><h1>Справочник услуг</h1><p>Здесь редактируются общие записи. Компоновка страницы «Услуги» настраивается отдельно.</p></div><button type="button" :disabled="locked" @click="requestClose">Вернуться к странице</button></header>
  <p v-if="notice" role="status">{{ notice }}</p><p v-if="error" role="alert">{{ error }}</p>
  <div v-if="discardAction" class="confirmation" role="alert"><p>Есть несохранённые изменения. Продолжить без их сохранения?</p><button type="button" @click="discardAndContinue">Продолжить без сохранения</button><button type="button" @click="discardAction=null">Остаться в форме</button></div>
  <div class="service-editor-layout"><aside>
    <button type="button" class="primary" :disabled="locked" @click="withDiscard(()=>guardedLoad(null))">Добавить услугу</button>
    <form @submit.prevent="async()=>{try{await loadList()}catch(e){error=e.message}}"><label>Найти услугу<input v-model="query" type="search" maxlength="200" /></label><button :disabled="locked">Найти</button></form>
    <label>Статус<select v-model="statusFilter" :disabled="locked" @change="async()=>{try{await loadList()}catch(e){error=e.message}}"><option value="">Все услуги</option><option v-for="(label,status) in statusLabels" :key="status" :value="status">{{ label }}</option></select></label><p v-if="!list.length&&!busy">Услуги по выбранным условиям не найдены.</p><p v-if="hasMore">Показаны первые 100 записей. Уточните поиск.</p>
    <ul><li v-for="row in list" :key="row.id"><button type="button" :aria-current="id===row.id?'true':undefined" :disabled="locked" @click="withDiscard(()=>guardedLoad(row.id))">{{ row.title }}<small v-if="row.publication_state" class="service-list-status">{{ statusLabels[row.publication_state] }}</small></button></li></ul>
  </aside><div>
    <p v-if="!form">Выберите услугу или добавьте новую. Сохранение черновика не публикует её.</p>
    <template v-else>
      <h2>{{ form.title || 'Новая услуга' }}</h2><p>{{ statusLabels[currentStatus] }}<template v-if="dirty"> · Есть несохранённые изменения</template></p>
      <div class="service-actions"><button type="button" class="primary" :disabled="Boolean(publicationPending)||pricesBlocked||busy||categoryPending||conflict||(!dirty&&!pending)" @click="save">{{ busy?'Сохранение…':pending?'Повторить тот же запрос':'Сохранить черновик услуги' }}</button><button v-if="id" type="button" :disabled="locked||dirty||conflict" @click="openPublication">Посмотреть как пациент</button>
      </div>
      <button v-if="group!=='Основное'" type="button" @click="group='Основное'">К основным сведениям</button><details><summary>Настройки карточки</summary><label>Раздел карточки<select v-model="group"><option v-for="name in groups.filter(name=>name!=='Проверка')" :key="name" :value="name">{{ name === 'Основное' ? 'Основные сведения' : name }}</option></select></label></details>
      <fieldset :disabled="locked">
        <template v-if="group==='Основное'">
          <label>Название услуги<input v-model="form.title" maxlength="300" /></label>
          <label>Краткое описание<textarea v-model="form.summary" maxlength="1000" rows="3" /></label><button type="button" @click="group='Варианты и места'">Места оказания · {{ form.locations.length }}</button><button type="button" @click="group='Стоимость'">Стоимость · {{ form.price_links.length }}</button><fieldset class="entry">
            <legend>Кто оказывает услугу</legend>
            <ul v-if="staffItems.length">
              <li v-for="employee in staffItems" :key="employee.id">
                {{ employee.name }} <button type="button" @click="removeStaffMember(employee.id)">Убрать из услуги</button>
              </li>
            </ul>
            <EmployeeDirectoryPicker :items="staffItems" @select="addStaffMember" />
          </fieldset>
          <details><summary>Разделы каталога · {{ form.category_ids.length }}</summary><fieldset class="entry"><legend>Выбрать разделы</legend><label v-for="category in categories" :key="category.id" class="check-row"><input v-model="form.category_ids" type="checkbox" :value="category.id" :disabled="form.category_ids.length>=10&&!form.category_ids.includes(category.id)" />{{ category.title }}</label></fieldset>
          <p v-if="!categories.length">Разделов каталога пока нет. Черновик можно сохранить сейчас.</p>
          <details><summary>Создать раздел каталога</summary><label>Название раздела каталога<input v-model="newCategory" maxlength="300" /></label><button type="button" @click="createCategory">Создать и выбрать</button><p>Новый раздел будет доступен для выбора в других услугах.</p></details>
          </details><details><summary>Другие названия услуги</summary><label>Официальное название<input v-model="form.official_title" maxlength="500" /></label><label>Названия для поиска — по одному на строке<textarea :value="form.search_aliases.join('\n')" rows="3" @input="form.search_aliases=$event.target.value.split('\n').map(x=>x.trim()).filter(Boolean)" /></label></details>
        </template>
        <template v-else-if="group==='Описание'">
          <div v-for="block in blocks.filter(row=>row.id!==staffBlockId)" :key="block.id"><template v-if="block.type==='text'"><label>Заголовок текста<input v-model="block.settings.title" /></label><RichTextEditor v-if="!locked" :model-value="resolveRichText(block.settings.descriptionHtml,block.settings.description)" @edit="value=>block.settings.descriptionHtml=value" /></template><label v-else-if="block.type==='heading'">Подзаголовок<input v-model="block.settings.text" /></label><p v-else>Дополнительный блок «{{ block.name || block.type }}» сохраняется без изменения.</p></div>
          <button type="button" :disabled="blocks.length>=100" @click="addText">Добавить текст описания</button>
        </template>
        <template v-else-if="group==='Условия'">
          
          <label>Требуется направление врача?<select v-model="form.referral_required"><option :value="null">Не уточнено</option><option :value="true">Да</option><option :value="false">Нет</option></select></label>
          <label>Возраст и ограничения<textarea v-model="form.age_note" maxlength="500" /></label><label>Необходимые документы<textarea v-model="form.required_documents" maxlength="2000" /></label>
          <p>Указывайте только подтверждённые условия. Цена не определяет возможность получения по ОМС.</p>
        </template>
        <template v-if="group==='Варианты и места'"><h3>Где оказывают услугу</h3>
          <div v-for="(variant,index) in form.variants" :key="variant.id" class="entry" @input="clearInstructionChecks"><label>Название варианта<input v-model="variant.title" maxlength="300" /></label><label>Отличия<textarea v-model="variant.summary" maxlength="1000" /></label><button type="button" @click="removeVariant(index)">Убрать вариант из черновика</button></div>
          <button type="button" :disabled="form.variants.length>=20" @click="addVariant">Добавить вариант</button>
          <div v-for="(place,index) in form.locations" :key="place.id" class="entry"><label>Место оказания<input v-model="place.unit_label" maxlength="300" /></label><label>Подразделение<select v-model="place.department_id" @change="selectDepartment(place)"><option :value="null">Указать место вручную</option><option v-if="place.department_id&&!links.departments.some(row=>row.id===place.department_id)" :value="place.department_id">Ранее выбранное подразделение — сейчас недоступно</option><option v-for="department in links.departments" :key="department.id" :value="department.id">{{ department.title }}</option></select></label><label>Контакт для записи<select :value="place.contact_ref&&contactIndex(place)<0?'unavailable':contactIndex(place)<0?'':String(contactIndex(place))" @change="selectContact(place,$event.target.value)"><option value="">Не выбран</option><option v-if="place.contact_ref&&contactIndex(place)<0" value="unavailable" disabled>Ранее выбранный контакт — выберите актуальный</option><option v-for="(contact,contactNumber) in links.contacts" :key="contactNumber" :value="String(contactNumber)">{{ contact.label }}{{ contact.address?' · '+contact.address:'' }}</option></select></label><label>Адрес<input v-model="place.address" maxlength="500" /></label><label>Кабинет<input v-model="place.room" maxlength="100" /></label><label>{{ place.room ? 'Время работы кабинета' : 'Время работы места оказания' }}<input v-model="place.opening_hours" maxlength="500" /></label><label>График записи<input v-model="place.appointment_hours" maxlength="500" /></label>
            <fieldset v-if="form.variants.length"><legend>Для каких вариантов</legend><p>Если ничего не выбрано, место относится ко всей услуге.</p><label v-for="variant in form.variants" :key="variant.id" class="check-row"><input v-model="place.variant_ids" type="checkbox" :value="variant.id" />{{ variant.title || 'Вариант без названия' }}</label></fieldset>
            <button type="button" @click="form.locations.splice(index,1)">Убрать место из черновика</button>
          </div><button type="button" :disabled="form.locations.length>=20" @click="addLocation">Добавить место оказания</button>
          <p>Здесь доступны опубликованные подразделения и контакты. Выбор сохраняется только в черновике услуги; общие справочники не меняются.</p><p v-if="linkError" role="alert">{{ linkError }}</p><button type="button" @click="loadLinks">Обновить список связей</button>
        </template>
        <template v-else-if="group==='Подготовка'">
          <p>Инструкции относятся к черновику этой услуги. Пустой выбор вариантов означает применимость ко всей услуге. Сведения о том, что подготовка не требуется, также должны иметь проверенный источник.</p>
          <div v-for="(instruction,index) in form.instructions" :key="instruction.id" class="entry">
            <label>Название инструкции<input v-model="instruction.title" maxlength="300" @input="instruction.checked_at=null" /></label>
            <label>Источник на официальном сайте<input v-model="instruction.url" type="url" maxlength="2048" @input="instruction.checked_at=null" /></label>
            <label>Подготовка и пояснения<textarea v-model="instruction.summary" maxlength="10000" rows="6" @input="instruction.checked_at=null" /></label>
            <fieldset v-if="form.variants.length"><legend>Для каких вариантов</legend><label v-for="variant in form.variants" :key="variant.id" class="check-row"><input v-model="instruction.variant_ids" type="checkbox" :value="variant.id" @change="instruction.checked_at=null" />{{ variant.title || 'Вариант без названия' }}</label></fieldset>
            <label class="check-row"><input type="checkbox" :checked="Boolean(instruction.checked_at)" @change="instruction.checked_at=$event.target.checked?new Date().toISOString():null" />Источник, текст подготовки и применимость проверены</label>
            <button type="button" @click="form.instructions.splice(index,1)">Убрать инструкцию из черновика</button>
          </div>
          <button type="button" :disabled="form.instructions.length>=20" @click="addInstruction">Добавить инструкцию</button>
          <p>Сохранение не публикует инструкцию. Непроверенные инструкции не включаются в предпросмотр.</p>
        </template>
        <template v-else-if="group==='Стоимость'"><p>Выберите позиции из общего прейскуранта.</p></template>
        <template v-else-if="group==='Источники'">
          <div v-for="(source,index) in form.sources" :key="index" class="entry"><label>Источник на официальном сайте<input v-model="source.url" @input="source.checked_at=null" type="url" maxlength="2048" /></label><label>Что проверено<textarea v-model="source.note" maxlength="500" /></label><label class="check-row"><input type="checkbox" :checked="Boolean(source.checked_at)" @change="source.checked_at=$event.target.checked?new Date().toISOString():null" />Сведения сверены с этим источником</label><p v-if="source.checked_at">Отметка проверки: {{ new Date(source.checked_at).toLocaleDateString('ru-RU') }}</p><button type="button" @click="form.sources.splice(index,1)">Убрать источник</button></div><button type="button" :disabled="form.sources.length>=20" @click="addSource">Добавить источник</button><label>Что нужно уточнить<textarea v-model="form.review_note" maxlength="1000" /></label>
          <p>Подготовка заполняется в отдельной вкладке. Стоимость выбирается во вкладке «Стоимость». Публикация выполняется отдельно после проверки заполнения. Не вводите цену в описание вместо позиции прейскуранта.</p>
        </template>
      </fieldset>
      <fieldset v-if="group==='Стоимость' || group==='Условия'" :disabled="locked"><label>Условия получения<select v-model="form.conditions"><option value="unknown">Не уточнено</option><option value="oms">По ОМС</option><option value="paid">Платно</option><option value="both">По ОМС и платно</option></select></label></fieldset>
      <ServicePricesEditor :key="id||'new-service'" v-show="group==='Стоимость'" v-model="form.price_links" :variants="form.variants" :locked="busy||Boolean(pending)||Boolean(categoryPending)||conflict" @blocked="pricesBlocked=$event" @changed="readiness=null;showPreview=false" />
      <section v-if="group==='Проверка' && showPreview && readiness" class="service-preview" aria-label="Вид карточки для пациента">
        <h3>Как увидит пациент</h3>
        <p>Показана сохранённая карточка. Ссылки работают на сайте после публикации.</p>
        <div @click.capture="preventPreviewNavigation"><PageRenderer :blocks="previewBlocks" :navigation-enabled="false" /></div>
      </section>
      <section v-if="group==='Проверка' || publicationPending" class="service-publication">
        <h3>Публикация</h3>
        <p>{{ publication?.active ? 'Сейчас пациентам доступна опубликованная версия.' : 'Услуга пока доступна только в CMS.' }}</p>
        <p v-if="dirty">Сохраните изменения, чтобы посмотреть обновлённую карточку.</p>
        <button v-else-if="!readiness && !publicationPending" type="button" :disabled="locked||conflict" @click="openPublication">{{ busy ? 'Готовим карточку…' : 'Загрузить карточку' }}</button>
        <template v-else-if="publicationIssues.length">
          <p>Перед публикацией нужно поправить:</p>
          <ul><li v-for="issue in publicationIssues" :key="issue.code">{{ issue.message }}</li></ul>
        </template>
        <template v-else-if="readiness?.checks_passed && showPreview">
          <label class="check-row"><input v-model="publicationReviewed" type="checkbox" :disabled="locked||dirty" />Я проверил сведения в карточке</label>
          <button type="button" class="primary" :disabled="locked||dirty||!publicationReviewed" @click="changePublication(true)">{{ publication?.active ? 'Обновить на сайте' : 'Показать на сайте' }}</button>
        </template>
        <details v-if="readiness"><summary>Что проверила CMS</summary>
          <ul class="readiness-list"><li v-for="check in readiness.checks" :key="check.code">{{ check.ok ? checkLabel(check.code) : check.message }}</li></ul>
          <p v-for="warning in readiness.warnings" :key="warning">{{ warning }}</p>
        </details>
        <div v-if="publication?.active" class="service-public-actions">
          <a :href="publication.path" target="_blank" rel="noopener">Открыть опубликованную услугу</a>
          <button v-if="!confirmRemoval" type="button" :disabled="locked||dirty" @click="confirmRemoval=true">Убрать с сайта</button>
          <template v-else>
            <p>Услуга исчезнет из каталога, а черновик останется в CMS.</p>
            <button type="button" :disabled="locked||dirty" @click="confirmRemoval=false;changePublication(false)">Подтвердить снятие</button>
            <button type="button" @click="confirmRemoval=false">Отмена</button>
          </template>
        </div>
        <button v-if="publicationPending" type="button" :disabled="busy||pricesBlocked" @click="changePublication()">Повторить запрос публикации</button>
      </section>
      <div v-if="conflict" class="confirmation"><p>Услугу изменил другой сотрудник. Ваши правки сохранены в форме. Получите серверную версию для сравнения.</p><button type="button" :disabled="busy" @click="getServerCopy">Получить версию с сервера</button></div>
      <div v-if="serverCopy" class="confirmation"><h3>На сервере: {{ serverCopy.draft.title }}</h3><p>{{ serverCopy.draft.summary }}</p><details><summary>Посмотреть все сведения серверного черновика</summary><pre>{{ serverCopy.draft }}</pre></details><button type="button" @click="hydrate(serverCopy);error=''">Заменить мою форму серверной версией</button><button type="button" @click="serverCopy=null">Оставить мои правки</button></div>
      <button v-if="categoryPending" type="button" :disabled="busy" @click="createCategory">Повторить создание направления</button>



    </template>
  </div></div>
</section></template>
<style scoped>
.service-editor{font:14px/1.5 Montserrat,Arial,sans-serif;color:var(--editor-ink,#313b48);background:white;padding:24px}.service-editor header{display:flex;justify-content:space-between;align-items:start;gap:20px}.service-editor h1{font-size:26px;margin:0}.service-editor h2{font-size:21px}.service-editor-layout{display:grid;grid-template-columns:260px minmax(0,1fr);gap:28px}.service-editor aside ul{list-style:none;padding:0}.service-editor aside li button{width:100%;text-align:left}.service-editor label{display:grid;gap:6px;margin:14px 0}.service-editor input,.service-editor textarea,.service-editor select{min-width:0;width:100%;box-sizing:border-box;font:inherit;color:inherit;padding:9px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;background:white}.service-editor input[type=checkbox]{width:auto;flex-shrink:0}.service-editor label.check-row{display:flex;align-items:start;gap:8px}.service-editor button{font:inherit;font-size:13px;padding:9px 12px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;background:white;color:inherit;cursor:pointer;margin:4px 4px 4px 0}.service-editor .primary{background:var(--editor-accent,#ff6f15);border-color:var(--editor-accent,#ff6f15);font-weight:600}.service-editor button:disabled{opacity:.55;cursor:default}.service-editor [aria-current]{background:#fff4e9;border-left:3px solid #ff6f15}.service-editor fieldset{border:0;padding:0;min-width:0}.service-editor .entry,.service-editor .confirmation{padding:14px;border:1px solid var(--editor-border,#dbe0e8);border-radius:8px;margin:14px 0}.service-editor .confirmation{background:#fff4e9}.service-editor pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:250px;overflow:auto}.service-preview{border:1px solid var(--editor-border,#dbe0e8);padding:16px;margin:16px 0}.readiness-list{padding-left:22px}.readiness-list li{margin:8px 0}.form-groups{display:flex;flex-wrap:wrap;gap:4px}.service-editor :is(input,textarea,select,button):focus-visible{outline:2px solid #ff6f15;outline-offset:3px}@media(max-width:780px){.service-editor-layout{grid-template-columns:1fr}.service-editor{padding:14px}.service-editor header{flex-direction:column}}
.service-actions{display:flex;flex-wrap:wrap;gap:8px;position:sticky;top:0;z-index:2;background:white;padding:8px 0}
.service-publication{display:grid;gap:8px}.service-publication button{justify-self:start}.service-public-actions{margin-top:8px}.service-public-actions a{margin-right:12px}
.service-list-status{display:block;color:#546171;font-size:12px;margin-top:3px}
</style>
