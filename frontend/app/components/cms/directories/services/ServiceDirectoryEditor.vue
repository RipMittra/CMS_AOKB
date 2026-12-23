<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useNotificationSource } from "~/composables/useNotifications.js"
import { createUuid } from '../../../../shared/cryptoCompat.js'
import {computed,ref,watch,onMounted,onBeforeUnmount} from 'vue'
import {apiRequest} from '../../../../api/index.js'
import {toEditorBlocks,writeDocument} from '../../../../shared/pageDocument.js'
import {serviceDraftRequest} from '../../../../shared/serviceDraftRequests.js'
import RichTextEditor from '../../../ui/RichTextEditor.vue'
import PageRenderer from '../../../rendering/PageRenderer.vue'
import ServicePricesEditor from './ServicePricesEditor.vue'
import NsiServicePicker from '../nsi/NsiServicePicker.vue'
import ServicePricePicker from './ServicePricePicker.vue'
import EmployeeDirectoryPicker from '../employees/EmployeeDirectoryPicker.vue'
import {resolveRichText} from '../../../../utils/sanitize'
const emit=defineEmits(['close'])
const clone=value=>JSON.parse(JSON.stringify(value))
const list=ref([]),categories=ref([]),query=ref(''),hasMore=ref(false),form=ref(null),blocks=ref([]),id=ref(null),revision=ref(null),baseline=ref('')
const selectedServiceIds=ref([]),batchIssues=ref([])
const excelSource=ref(null),excelMatches=ref([]),excelBusy=ref(false),excelError=ref('')
const busy=ref(false),notice=ref(''),error=ref(''),group=ref('Основное'),pending=ref(null),conflict=ref(false),serverCopy=ref(null),discardAction=ref(null)
useTransportErrorSource(error)
useNotificationSource(notice, "info")
const publication=ref(null),publicationPending=ref(null),publicationReviewed=ref(false)
const pricesBlocked=ref(false),confirmRemoval=ref(false)
watch([id,group],()=>{confirmRemoval.value=false})
const newCategory=ref(''),categoryPending=ref(null)
const links=ref({contacts:[],departments:[]}),linkError=ref(''),readiness=ref(null),showPreview=ref(false)
const groups=['Основное','Оказание услуги','Дополнительно']
const selectedNsi=ref(null), nsiCurrent=ref(false), creationSource=ref(null), creating=ref(false)
const typeFilter=ref(''), departmentFilter=ref(''), conditionsFilter=ref(''), showFilters=ref(false)
const offset=ref(0),nextOffset=ref(null),total=ref(0),listBusy=ref(false)
const publicationOpen=ref(false), deletePending=ref(null), deleteConfirm=ref(false)
let searchTimer
function priceLabel(row){
 const p=row.price_summary
 if(p?.status==='oms')return 'ОМС'
 if(p?.status!=='available')return '—'
 return p.min===p.max ? p.min+' ₽' : p.min+'–'+p.max+' ₽'
}
function selectNsi(row){
 selectedNsi.value=row;nsiCurrent.value=Boolean(row);form.value.nsi_id=row?.id??null
 if(row){form.value.service_type='medical';form.value.official_title=row.name.slice(0,500);if(!form.value.title.trim())form.value.title=row.name.slice(0,300)}
 else form.value.official_title=''
 if(!id.value && creationSource.value?.type!=='manual')creationSource.value={type:'manual'}
}
function changeType(){
 if(form.value.service_type==='nonmedical'){selectedNsi.value=null;form.value.nsi_id=null;nsiCurrent.value=false;form.value.official_title=''}
 if(!id.value)creationSource.value={type:'manual'}
}
async function startCreate(mode,row=null){
 await guardedLoad(null)
 if(!form.value)return
 creating.value=false;creationSource.value={type:mode}
 if(mode==='price'){
  form.value.service_type=row.service_type;form.value.nsi_id=row.nsi?.id??null;selectedNsi.value=row.nsi;nsiCurrent.value=Boolean(row.nsi)
  form.value.title=row.title.slice(0,300);form.value.official_title=row.nsi?.name?.slice(0,500)||'';form.value.conditions='paid'
  form.value.price_links=[{id:createUuid(),revision_id:row.revision_id,item_id:row.id,variant_ids:[]}]
  creationSource.value.item_id=row.id
 }else if(mode==='nsi'){
  form.value.service_type='medical';form.value.nsi_id=row.id;selectedNsi.value=row;nsiCurrent.value=true
  form.value.title=row.name.slice(0,300);form.value.official_title=row.name.slice(0,500)
  creationSource.value.nsi_id=row.id
 }
}
function returnToList(){withDiscard(()=>{deleteConfirm.value=false;form.value=null;blocks.value=[];id.value=null;baseline.value='';newCategory.value='';publicationOpen.value=false;creating.value=false;creationSource.value=null;conflict.value=false;serverCopy.value=null;publication.value=null;selectedNsi.value=null;pricesBlocked.value=false})}
function focusIssue(code){
 if(code==='locations'||code.startsWith('contact_')||code.startsWith('department_'))group.value='Оказание услуги'
 else if(code==='sources'||code.startsWith('instruction_')||code==='heading'||code==='description_blocks')group.value='Дополнительно'
 else group.value='Основное'
 publicationOpen.value=false
}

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
const locked=computed(()=>Boolean(deletePending.value)||Boolean(publicationPending.value)||pricesBlocked.value||busy.value||Boolean(pending.value)||Boolean(categoryPending.value))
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
  publicationOpen.value=true
  if(!readiness.value)await checkReadiness()
  if(readiness.value)showPreview.value=true
}
async function publishSimply(){
  await checkReadiness()
  if(readiness.value?.checks_passed)await changePublication(true)
  else publicationOpen.value=true
}
function selectVisibleServices(){
 const next=list.value.filter(row=>row.publication_state!=='published').map(row=>row.id)
 selectedServiceIds.value=[...new Set([...selectedServiceIds.value,...next])].slice(0,100)
 batchIssues.value=[]
}
async function loadExcelPrices(){
 excelBusy.value=true;excelError.value=''
 try{const result=await apiRequest('/cms/services/excel-prices/'+(id.value?'?service_id='+encodeURIComponent(id.value):''));excelSource.value=result.source;excelMatches.value=result.matches}
 catch(e){excelError.value=e.message}finally{excelBusy.value=false}
}
async function uploadExcel(event){
 const file=event.target.files?.[0]
 if(!file)return
 excelBusy.value=true;excelError.value=''
 try{const data=new FormData();data.append('file',file);await apiRequest('/cms/services/excel-prices/',{method:'POST',body:data});await loadExcelPrices()}
 catch(e){excelError.value=e.message}finally{excelBusy.value=false;event.target.value=''}
}
function useExcelPrice(row){form.value.manual_price=row.amount;notice.value='Цена перенесена из совпадающей строки Excel. Сохраните услугу.'}
async function publishSelectedServices(){
 if(!selectedServiceIds.value.length||busy.value)return
 busy.value=true;error.value='';notice.value='';batchIssues.value=[]
 try{
  const result=await apiRequest('/cms/services/publish-batch/',{method:'POST',body:JSON.stringify({operation_id:createUuid(),ids:selectedServiceIds.value})})
  selectedServiceIds.value=[];notice.value=`Опубликовано услуг: ${result.published}.`;await loadList()
 }catch(e){batchIssues.value=e.details?.issues??[];error.value=batchIssues.value.length?'Исправьте сведения указанных услуг.':e.message}
 finally{busy.value=false}
}
function checkLabel(code){if(code==='prices')return 'Действующие цены выбраны';if(code==='price_coverage')return 'Стоимость указана для всех вариантов';if(code.startsWith('price_'))return 'Цена '+code.split('_')[1]+' проверена';if(code==='instructions')return 'Сведения о подготовке добавлены';if(code==='instruction_coverage')return 'Подготовка указана для всех вариантов';if(code.startsWith('instruction_'))return 'Инструкция '+code.split('_')[1]+' проверена';return ({nsi:'Соответствие НСИ проверено',summary:'Краткое описание заполнено',category:'Направление выбрано',conditions:'Условия указаны',referral:'Необходимость направления указана',description:'Описание заполнено',description_blocks:'Состав блоков подходит',heading:'Уровни заголовков подходят',sources:'Есть отметка проверки источника',locations:'Место оказания указано',path:'Адрес свободен в CMS',service_path:'Адрес не занят другой услугой'})[code]||(code.startsWith('contact_')?'Контакт места '+code.split('_')[1]+' актуален':code.startsWith('department_')?'Подразделение места '+code.split('_')[1]+' опубликовано':'Адрес места '+code.split('_')[1]+' указан')}
function preventPreviewNavigation(event){if(event.target.closest('a'))event.preventDefault()}
async function loadList(start=offset.value){
  const request=++listRequest
  listBusy.value=true
  const params=new URLSearchParams({q:query.value.trim(),limit:'50',offset:String(start),publication_state:statusFilter.value,service_type:typeFilter.value,department_id:departmentFilter.value,conditions:conditionsFilter.value})
  try{
    const data=await apiRequest('/cms/services/?'+params)
    if(request!==listRequest)return
    list.value=data.items;hasMore.value=data.has_more;offset.value=start;total.value=data.total;nextOffset.value=data.next_offset
  }catch(e){if(request===listRequest)error.value=e.message}
  finally{if(request===listRequest)listBusy.value=false}
}
watch([query,statusFilter,typeFilter,departmentFilter,conditionsFilter],()=>{
 clearTimeout(searchTimer);listRequest++;listBusy.value=true
 searchTimer=setTimeout(()=>loadList(0),220)
})
function hydrate(data){publication.value=data.publication;publicationReviewed.value=false;readiness.value=null;showPreview.value=false;id.value=data.id;revision.value=data.draft_revision;form.value=clone(data.draft);selectedNsi.value=data.nsi; nsiCurrent.value=data.nsi_current;creationSource.value=null;blocks.value=toEditorBlocks(data.draft.content);baseline.value=fingerprint.value;conflict.value=false;serverCopy.value=null;void loadExcelPrices()}
async function guardedLoad(target){
  busy.value=true;error.value=''
  try{if(target){hydrate(await apiRequest('/cms/services/'+target+'/'))}else{
    publication.value=null;publicationReviewed.value=false;id.value=null;revision.value=null;selectedNsi.value=null;nsiCurrent.value=false;creationSource.value=null;form.value={title:'',official_title:'',service_type:'nonmedical',nsi_id:null,summary:'',manual_price:null,search_aliases:[],category_ids:[],content:{schemaVersion:2,blocks:[]},conditions:'unknown',referral_required:null,age_note:'',required_documents:'',variants:[],locations:[],instructions:[],price_links:[],sources:[],review_note:''};blocks.value=[];baseline.value=fingerprint.value;conflict.value=false;serverCopy.value=null
  }readiness.value=null;showPreview.value=false;newCategory.value='';group.value='Основное';publicationOpen.value=false;deleteConfirm.value=false;notice.value=''}catch(e){error.value=e.message}finally{busy.value=false}
}
function withDiscard(action){if(locked.value)return;if(dirty.value){discardAction.value=action}else action()}
function discardAndContinue(){const action=discardAction.value;discardAction.value=null;if(action)action()}
function requestClose(){withDiscard(()=>{form.value=null;blocks.value=[];newCategory.value='';baseline.value='';emit('close')})}
defineExpose({requestClose,hasUnsaved:()=>dirty.value||Boolean(pending.value)||Boolean(categoryPending.value)||Boolean(publicationPending.value)||Boolean(deletePending.value)})
async function createCategory(){
  if(busy.value||!form.value)return
  error.value=''
  const existing=categories.value.find(row=>row.title.trim().toLocaleLowerCase('ru')===newCategory.value.trim().toLocaleLowerCase('ru'))
  if(!categoryPending.value && form.value.category_ids.length>=10 && (!existing || !form.value.category_ids.includes(existing.id))){error.value='Уже выбрано десять направлений. Сначала снимите лишнюю отметку.';return}
  if(!categoryPending.value && existing){form.value.category_ids=[...new Set([...form.value.category_ids,existing.id])];newCategory.value='';notice.value='Выбрано уже существующее направление. Сохраните услугу, чтобы закрепить выбор.';return}
  if(!categoryPending.value){if(!newCategory.value.trim()){error.value='Укажите название направления.';return}const client=createUuid();categoryPending.value={operation_id:createUuid(),client_id:client,title:newCategory.value.trim(),slug:'category-'+client}}
  busy.value=true
  try{
    const category=await apiRequest('/cms/service-categories/',{method:'POST',body:JSON.stringify(categoryPending.value)})
    if(!categories.value.some(row=>row.id===category.id))categories.value.push(category)
    form.value.category_ids=[...new Set([...form.value.category_ids,category.id])];newCategory.value='';categoryPending.value=null
    notice.value='Направление создано в общем справочнике. Чтобы закрепить выбор, сохраните черновик услуги. Публичный сайт не изменился.'
  }catch(e){if(e.status&&e.status<500){categoryPending.value=null;error.value=e.message}else error.value='Результат создания направления неизвестен. Повторите тот же запрос кнопкой ниже.'}
  finally{busy.value=false}
}
function addText(){blocks.value.push({id:createUuid(),type:'text',name:'Описание услуги',settings:{title:'',descriptionHtml:'<p></p>'}})}
function clearInstructionChecks(){for(const instruction of form.value.instructions)instruction.checked_at=null}
function addVariant(){if(form.value.variants.length<20){clearInstructionChecks();form.value.variants.push({id:createUuid(),title:'',summary:''})}}
function removeVariant(index){const removed=form.value.variants[index].id;if([...form.value.instructions,...form.value.price_links].some(row=>row.variant_ids.includes(removed))){error.value='Сначала измените применимость инструкций и цен, использующих этот вариант.';return}clearInstructionChecks();form.value.variants.splice(index,1);for(const place of form.value.locations)place.variant_ids=place.variant_ids.filter(value=>value!==removed)}
function addInstruction(){if(form.value.instructions.length<20)form.value.instructions.push({id:createUuid(),title:'',url:'',summary:'',variant_ids:[],checked_at:null})}
function addLocation(){if(form.value.locations.length<20)form.value.locations.push({id:createUuid(),department_id:null,unit_label:'',address:'',room:'',opening_hours:'',appointment_hours:'',variant_ids:[],contact_ref:null,sources:[]})}
function addSource(){if(form.value.sources.length<20)form.value.sources.push({url:'',checked_at:null,note:''})}
async function changePublication(publish){
  if(busy.value||pricesBlocked.value||deletePending.value)return
  if(!publicationPending.value){
    if(dirty.value||!id.value||locked.value)return
    if(publish&&!readiness.value?.checks_passed)return
    publicationPending.value={endpoint:'/cms/services/'+id.value+(publish?'/publish/':'/unpublish/'),body:{operation_id:createUuid(),expected_publication_version:publication.value?.version||0,...(publish?{expected_revision:revision.value,review_fingerprint:readiness.value.review_fingerprint}:{})}}
  }
  busy.value=true;error.value=''
  try{const request=publicationPending.value;const data=await apiRequest(request.endpoint,{method:'POST',body:JSON.stringify(request.body)});hydrate(data);publicationPending.value=null;notice.value=data.publication?.active?'Услуга опубликована.':'Услуга снята с публикации.'
    try{await loadList()}catch{notice.value+=' Обновите список, чтобы увидеть новый статус.'}
  }
  catch(e){error.value=e.message;if(e.status&&e.status<500&&![401,403].includes(e.status)&&e.code!=='operation_in_progress'){publicationPending.value=null;readiness.value=null;publicationReviewed.value=false}}
  finally{busy.value=false}
}
async function save(){
  if(busy.value||deletePending.value||!form.value||conflict.value||categoryPending.value)return
  error.value='';notice.value=''
  if(newCategory.value.trim()){error.value='Сначала создайте направление или очистите его название.';return}
  try{
    if(!pending.value){
      const draft=clone(form.value);draft.content=writeDocument(blocks.value)
      if(!id.value&&!['medical','nonmedical'].includes(draft.service_type))throw new Error('Выберите тип услуги.')
      if(draft.service_type==='medical'&&!draft.nsi_id)throw new Error('Выберите запись НСИ.')
      if(!id.value&&creationSource.value?.type==='price'&&!draft.price_links.some(x=>x.item_id===creationSource.value.item_id))creationSource.value={type:'manual'}
      pending.value=serviceDraftRequest(id.value,revision.value,draft)
      if(!id.value)pending.value.body.source=creationSource.value||{type:'manual'}
    }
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
async function deleteDraft(){
  if(busy.value||!id.value||publication.value||dirty.value||conflict.value||pending.value||publicationPending.value||categoryPending.value||pricesBlocked.value)return
  if(!deletePending.value)deletePending.value={endpoint:'/cms/services/'+id.value+'/',body:{operation_id:createUuid(),expected_revision:revision.value}}
  busy.value=true;error.value=''
  try{
    await apiRequest(deletePending.value.endpoint,{method:'DELETE',body:JSON.stringify(deletePending.value.body)})
    deletePending.value=null;deleteConfirm.value=false;form.value=null;blocks.value=[];id.value=null;baseline.value='';publicationOpen.value=false
    notice.value='Черновик удалён.';await loadList(0)
  }catch(e){
    error.value=e.message
    if(e.status&&e.status<500&&![401,403].includes(e.status)&&e.code!=='operation_in_progress'){deletePending.value=null;if(e.code==='revision_conflict')conflict.value=true}
    else error.value='Результат удаления неизвестен. Повторите тот же запрос.'
  }finally{busy.value=false}
}
async function getServerCopy(){if(!id.value||busy.value)return;busy.value=true;try{serverCopy.value=await apiRequest('/cms/services/'+id.value+'/')}catch(e){error.value=e.message}finally{busy.value=false}}
function unload(event){if(dirty.value||pending.value||categoryPending.value||publicationPending.value||deletePending.value){event.preventDefault();event.returnValue=''}}
onMounted(async()=>{window.addEventListener('beforeunload',unload);busy.value=true;try{await loadList();categories.value=(await apiRequest('/cms/service-categories/')).items}catch(e){error.value=e.message}finally{busy.value=false}await loadLinks()})
onBeforeUnmount(()=>{clearTimeout(searchTimer);listRequest++;window.removeEventListener('beforeunload',unload)})
</script>
<template><section class="service-editor" aria-label="Справочник услуг">
  <header><div><h1>Услуги</h1><p>Управление информацией для пациентов.</p></div><button type="button" :disabled="locked" @click="requestClose">Вернуться к странице</button></header>
  <p v-if="error" role="alert" class="cms-context-error">{{ error }}</p>
  <div v-if="discardAction" class="confirmation" role="alert"><p>Есть несохранённые изменения. Продолжить без их сохранения?</p><button type="button" @click="discardAndContinue">Продолжить без сохранения</button><button type="button" @click="discardAction=null">Остаться в форме</button></div>
  <div class="service-editor-layout">
    <section v-if="!form" class="service-list">
      <div class="list-tools">
        <button type="button" class="primary" :disabled="locked" @click="creating=!creating">{{ creating?'Отмена':'+ Добавить услугу' }}</button>
        <input v-model="query" type="search" maxlength="200" placeholder="Поиск по названию или коду" aria-label="Поиск услуг"/>
        <select v-model="statusFilter" aria-label="Статус"><option value="">Все статусы</option><option v-for="(label,status) in statusLabels" :key="status" :value="status">{{ label }}</option></select>
        <button type="button" @click="showFilters=!showFilters">Фильтры</button>
      </div>
      <div class="list-tools"><button type="button" :disabled="locked||!list.length" @click="selectVisibleServices">Выбрать услуги на странице</button><button type="button" :disabled="locked||!selectedServiceIds.length" @click="publishSelectedServices">Опубликовать выбранные ({{selectedServiceIds.length}})</button><button v-if="selectedServiceIds.length" type="button" @click="selectedServiceIds=[]">Снять выбор</button></div>
      <ul v-if="batchIssues.length" class="readiness-list"><li v-for="issue in batchIssues" :key="issue.id">{{issue.title}}: {{issue.messages.join('; ')}}</li></ul>
      <div v-if="showFilters" class="list-tools">
        <label>Тип<select v-model="typeFilter"><option value="">Все</option><option value="medical">Медицинские</option><option value="nonmedical">Немедицинские</option><option value="legacy">Требуют классификации</option></select></label>
        <label>Подразделение<select v-model="departmentFilter"><option value="">Все</option><option v-for="d in links.departments" :key="d.id" :value="d.id">{{d.title}}</option></select></label>
        <label>Условия<select v-model="conditionsFilter"><option value="">Все</option><option value="oms">ОМС</option><option value="paid">Платно</option><option value="both">ОМС и платно</option><option value="unknown">Не уточнено</option></select></label>
      </div>
      <div v-if="creating" class="entry">
        <h2>Добавить услугу</h2>
        <button type="button" @click="startCreate('manual')">Добавить вручную</button>
        <details><summary>Выбрать из НСИ</summary><NsiServicePicker @update:model-value="row=>row&&startCreate('nsi',row)"/></details>
      </div>
      <p v-if="listBusy" role="status">Загрузка…</p>
      <div class="table-wrap">
        <table><thead><tr><th>Выбор</th><th>Название / код</th><th>Стоимость</th><th>Статус</th></tr></thead>
          <tbody><tr v-for="row in list" :key="row.id"><td><input v-model="selectedServiceIds" type="checkbox" :value="row.id" :disabled="locked||selectedServiceIds.length>=100&&!selectedServiceIds.includes(row.id)" :aria-label="'Выбрать услугу: '+row.title" /></td><td><button class="row-title" type="button" :disabled="locked" @click="guardedLoad(row.id)">{{row.title}}</button><small>{{row.code||(!row.service_type?'Требует классификации':'')}}</small></td><td>{{priceLabel(row)}}</td><td>{{statusLabels[row.publication_state]}}</td></tr></tbody>
        </table>
      </div>
      <p v-if="!list.length&&!listBusy">Услуги не найдены.</p>
      <div class="list-tools"><button type="button" :disabled="listBusy||!offset" @click="loadList(Math.max(0,offset-50))">Назад</button><span>{{total?offset+1:0}}–{{Math.min(offset+list.length,total)}} из {{total}}</span><button type="button" :disabled="listBusy||nextOffset===null" @click="loadList(nextOffset)">Далее</button></div>
    </section>
    <div v-else>
      <button type="button" :disabled="locked" @click="returnToList">← К списку услуг</button>
      <h2>{{ form.title || 'Новая услуга' }}</h2><p>{{ statusLabels[currentStatus] }}<template v-if="dirty"> · Есть несохранённые изменения</template></p>
      <div class="service-actions"><button type="button" class="primary" :disabled="Boolean(deletePending)||Boolean(publicationPending)||pricesBlocked||busy||categoryPending||conflict||(!dirty&&!pending&&Boolean(id))" @click="save">{{ busy?'Сохранение…':pending?'Повторить тот же запрос':'Сохранить черновик' }}</button><button v-if="id" type="button" :disabled="locked||dirty||conflict" @click="publishSimply">{{publication?.active?'Обновить на сайте':'Опубликовать услугу'}}</button></div>
      <details v-if="id&&!publication"><summary>Действия с черновиком</summary>
        <button v-if="!deleteConfirm&&!deletePending" type="button" :disabled="locked||dirty||conflict" @click="deleteConfirm=true">Удалить черновик</button>
        <div v-if="deleteConfirm||deletePending" class="confirmation"><p>Удалить неопубликованную услугу? Прейскурант и НСИ останутся без изменений.</p><button type="button" :disabled="busy||(!deletePending&&locked)" @click="deleteDraft">{{deletePending?'Повторить запрос':'Подтвердить удаление'}}</button><button v-if="!deletePending" type="button" @click="deleteConfirm=false">Отмена</button></div>
      </details>
      <nav class="form-groups" aria-label="Разделы редактора"><button v-for="name in groups" :key="name" type="button" :aria-current="group===name?'true':undefined" @click="group=name;publicationOpen=false">{{name}}</button></nav>
      <fieldset :disabled="locked">
        <template v-if="group==='Основное'">
          <label>Тип услуги<select v-model="form.service_type" @change="changeType"><option v-if="!form.service_type" :value="null">Требует классификации</option><option value="medical">Медицинская</option><option value="nonmedical">Немедицинская</option></select></label>
          <p v-if="!form.service_type">Существующая запись. Уточните её классификацию перед переходом на новую систему.</p>
          <details v-if="form.service_type==='medical'" :open="!selectedNsi||!nsiCurrent"><summary>НСИ: {{ selectedNsi?.code||'не выбрана' }}</summary>
            <p v-if="selectedNsi&&!nsiCurrent" role="alert" class="cms-context-error">Требуется проверка соответствия текущей версии.</p>
            <NsiServicePicker :model-value="selectedNsi" :disabled="locked" @update:model-value="selectNsi"/>
          </details>
          <label>Название для пациентов<input v-model="form.title" maxlength="300" /></label>
          <label>Цена, ₽ (необязательно)<input v-model="form.manual_price" type="number" min="0" step="0.01" inputmode="decimal" :disabled="form.price_links.length>0" placeholder="Без цены" /></label>
          <p v-if="form.price_links.length">Цена берётся из выбранной позиции прейскуранта. Удалите связь, чтобы ввести цену вручную.</p>
          <details class="entry"><summary>Цена из Excel (необязательно)</summary>
            <p v-if="excelSource">Загружен: {{excelSource.name}} · {{excelSource.count}} строк</p>
            <label>Загрузить новый Excel или CSV<input type="file" accept=".xlsx,.csv" :disabled="excelBusy||locked" @change="uploadExcel" /></label>
            <p v-if="excelError" role="alert" class="cms-context-error">{{excelError}}</p>
            <p v-if="excelBusy" role="status">Читаем файл…</p>
            <p v-if="!id">Сначала сохраните услугу, чтобы подобрать совпадающую строку.</p>
            <p v-else-if="excelSource&&!excelMatches.length&&!excelBusy">Совпадений кода и названия НСИ нет. Можно указать цену вручную или оставить её пустой.</p>
            <div v-for="row in excelMatches" :key="row.ordinal" class="excel-match"><span>{{row.code}} · {{row.title}} · {{row.amount}} ₽</span><button type="button" :disabled="locked||form.price_links.length>0" @click="useExcelPrice(row)">Взять цену</button></div>
          </details>
          <label>Краткое описание<textarea v-model="form.summary" maxlength="1000" rows="3" /></label>
          <label>Условия оказания<select v-model="form.conditions"><option value="unknown">Не уточнено</option><option value="oms">По ОМС</option><option value="paid">Платно</option><option value="both">По ОМС и платно</option></select></label>
<details><summary>Разделы каталога · {{ form.category_ids.length }}</summary><fieldset class="entry"><legend>Выбрать разделы</legend><label v-for="category in categories" :key="category.id" class="check-row"><input v-model="form.category_ids" type="checkbox" :value="category.id" :disabled="form.category_ids.length>=10&&!form.category_ids.includes(category.id)" />{{ category.title }}</label></fieldset>
          <p v-if="!categories.length">Разделов каталога пока нет. Черновик можно сохранить сейчас.</p>
          <details><summary>Создать раздел каталога</summary><label>Название раздела каталога<input v-model="newCategory" maxlength="300" /></label><button type="button" @click="createCategory">Создать и выбрать</button><p>Новый раздел будет доступен для выбора в других услугах.</p></details>
          </details><details><summary>Другие названия услуги</summary><label v-if="!form.service_type">Прежнее официальное название<input v-model="form.official_title" maxlength="500" /></label><label>Названия для поиска — по одному на строке<textarea :value="form.search_aliases.join('\n')" rows="3" @input="form.search_aliases=$event.target.value.split('\n').map(x=>x.trim()).filter(Boolean)" /></label></details>

        </template>
        <template v-else-if="group==='Оказание услуги'">
          <h3>Где оказывают услугу</h3>
          <div v-for="(place,index) in form.locations" :key="place.id" class="entry"><label>Место оказания<input v-model="place.unit_label" maxlength="300" /></label><label>Подразделение<select v-model="place.department_id" @change="selectDepartment(place)"><option :value="null">Указать место вручную</option><option v-if="place.department_id&&!links.departments.some(row=>row.id===place.department_id)" :value="place.department_id">Ранее выбранное подразделение — сейчас недоступно</option><option v-for="department in links.departments" :key="department.id" :value="department.id">{{ department.title }}</option></select></label><label>Контакт для записи<select :value="place.contact_ref&&contactIndex(place)<0?'unavailable':contactIndex(place)<0?'':String(contactIndex(place))" @change="selectContact(place,$event.target.value)"><option value="">Не выбран</option><option v-if="place.contact_ref&&contactIndex(place)<0" value="unavailable" disabled>Ранее выбранный контакт — выберите актуальный</option><option v-for="(contact,contactNumber) in links.contacts" :key="contactNumber" :value="String(contactNumber)">{{ contact.label }}{{ contact.address?' · '+contact.address:'' }}</option></select></label><label>Адрес<input v-model="place.address" maxlength="500" /></label><label>Кабинет<input v-model="place.room" maxlength="100" /></label><label>{{ place.room ? 'Время работы кабинета' : 'Время работы места оказания' }}<input v-model="place.opening_hours" maxlength="500" /></label><label>График записи<input v-model="place.appointment_hours" maxlength="500" /></label>
            <fieldset v-if="form.variants.length"><legend>Для каких вариантов</legend><p>Если ничего не выбрано, место относится ко всей услуге.</p><label v-for="variant in form.variants" :key="variant.id" class="check-row"><input v-model="place.variant_ids" type="checkbox" :value="variant.id" />{{ variant.title || 'Вариант без названия' }}</label></fieldset>
            <button type="button" @click="form.locations.splice(index,1)">Убрать место из черновика</button>
          </div><button type="button" :disabled="form.locations.length>=20" @click="addLocation">Добавить место оказания</button>
          <p>Здесь доступны опубликованные подразделения и контакты. Выбор сохраняется только в черновике услуги; общие справочники не меняются.</p><p v-if="linkError" role="alert" class="cms-context-error">{{ linkError }}</p><button type="button" @click="loadLinks">Обновить список связей</button>
<fieldset class="entry">
            <legend>Кто оказывает услугу</legend>
            <ul v-if="staffItems.length">
              <li v-for="employee in staffItems" :key="employee.id">
                {{ employee.name }} <button type="button" @click="removeStaffMember(employee.id)">Убрать из услуги</button>
              </li>
            </ul>
            <EmployeeDirectoryPicker :items="staffItems" @select="addStaffMember" />
          </fieldset>

        </template>
        <template v-else>
          <details><summary>Подготовка · {{form.instructions.length}}</summary>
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

          </details>
          <details><summary>Направление, документы и ограничения</summary>
          <label>Требуется направление врача?<select v-model="form.referral_required"><option :value="null">Не уточнено</option><option :value="true">Да</option><option :value="false">Нет</option></select></label>
          <label>Возраст и ограничения<textarea v-model="form.age_note" maxlength="500" /></label><label>Необходимые документы<textarea v-model="form.required_documents" maxlength="2000" /></label>
          <p>Указывайте только подтверждённые условия. Цена не определяет возможность получения по ОМС.</p>

          </details>
          <details><summary>Варианты услуги · {{form.variants.length}}</summary>
          <div v-for="(variant,index) in form.variants" :key="variant.id" class="entry" @input="clearInstructionChecks"><label>Название варианта<input v-model="variant.title" maxlength="300" /></label><label>Отличия<textarea v-model="variant.summary" maxlength="1000" /></label><button type="button" @click="removeVariant(index)">Убрать вариант из черновика</button></div>
          <button type="button" :disabled="form.variants.length>=20" @click="addVariant">Добавить вариант</button>

          </details>
          <details><summary>Развёрнутое описание и дополнительные блоки</summary>
          <div v-for="block in blocks.filter(row=>row.id!==staffBlockId)" :key="block.id"><template v-if="block.type==='text'"><label>Заголовок текста<input v-model="block.settings.title" /></label><RichTextEditor v-if="!locked" :model-value="resolveRichText(block.settings.descriptionHtml,block.settings.description)" @edit="value=>block.settings.descriptionHtml=value" /></template><label v-else-if="block.type==='heading'">Подзаголовок<input v-model="block.settings.text" /></label><p v-else>Дополнительный блок «{{ block.name || block.type }}» сохраняется без изменения.</p></div>
          <button type="button" :disabled="blocks.length>=100" @click="addText">Добавить текст описания</button>

          </details>
          <details><summary>Источники и проверка · {{form.sources.length}}</summary>
          <div v-for="(source,index) in form.sources" :key="index" class="entry"><label>Источник на официальном сайте<input v-model="source.url" @input="source.checked_at=null" type="url" maxlength="2048" /></label><label>Что проверено<textarea v-model="source.note" maxlength="500" /></label><label class="check-row"><input type="checkbox" :checked="Boolean(source.checked_at)" @change="source.checked_at=$event.target.checked?new Date().toISOString():null" />Сведения сверены с этим источником</label><p v-if="source.checked_at">Отметка проверки: {{ new Date(source.checked_at).toLocaleDateString('ru-RU') }}</p><button type="button" @click="form.sources.splice(index,1)">Убрать источник</button></div><button type="button" :disabled="form.sources.length>=20" @click="addSource">Добавить источник</button><label>Что нужно уточнить<textarea v-model="form.review_note" maxlength="1000" /></label>

          </details>
        </template>
      </fieldset>
      <details v-show="group==='Основное'" class="entry"><summary>Цена из Excel прейскуранта (необязательно)</summary><ServicePricesEditor :key="id||'new-service'" v-model="form.price_links" :variants="form.variants" :service-type="form.service_type||''" :nsi-id="form.nsi_id" :locked="locked||conflict||form.manual_price!==null&&form.manual_price!==''" @blocked="pricesBlocked=$event" @changed="readiness=null;showPreview=false" /></details>
      <section v-if="publicationOpen && showPreview && readiness" class="service-preview" aria-label="Вид карточки для пациента">
        <h3>Как увидит пациент</h3>
        <p>Показана сохранённая карточка. Ссылки работают на сайте после публикации.</p>
        <div @click.capture="preventPreviewNavigation"><PageRenderer :blocks="previewBlocks" :navigation-enabled="false" /></div>
      </section>
      <section v-if="publicationOpen || publicationPending" class="service-publication">
        <h3>Публикация</h3>
        <p>{{ publication?.active ? 'Сейчас пациентам доступна опубликованная версия.' : 'Услуга пока доступна только в CMS.' }}</p>
        <p v-if="dirty">Сохраните изменения, чтобы посмотреть обновлённую карточку.</p>
        <button v-else-if="!readiness && !publicationPending" type="button" :disabled="locked||conflict" @click="openPublication">{{ busy ? 'Готовим карточку…' : 'Загрузить карточку' }}</button>
        <template v-else-if="publicationIssues.length">
          <p>Перед публикацией нужно поправить:</p>
          <ul><li v-for="issue in publicationIssues" :key="issue.code">{{ issue.message }} <button type="button" @click="focusIssue(issue.code)">Исправить</button></li></ul>
        </template>
        <template v-else-if="readiness?.checks_passed && showPreview">
          <button type="button" class="primary" :disabled="locked||dirty" @click="changePublication(true)">{{ publication?.active ? 'Обновить на сайте' : 'Показать на сайте' }}</button>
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



  </div></div>
</section></template>
<style scoped>
.service-editor{font:14px/1.5 Montserrat,Arial,sans-serif;color:var(--editor-ink,#313b48);background:white;padding:24px}.service-editor header{display:flex;justify-content:space-between;align-items:start;gap:20px}.service-editor h1{font-size:26px;margin:0}.service-editor h2{font-size:21px}.service-editor-layout{display:grid;grid-template-columns:minmax(0,1fr);gap:16px}.service-editor aside ul{list-style:none;padding:0}.service-editor aside li button{width:100%;text-align:left}.service-editor label{display:grid;gap:6px;margin:14px 0}.service-editor input,.service-editor textarea,.service-editor select{min-width:0;width:100%;box-sizing:border-box;font:inherit;color:inherit;padding:9px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;background:white}.service-editor input[type=checkbox]{width:auto;flex-shrink:0}.service-editor label.check-row{display:flex;align-items:start;gap:8px}.service-editor button{font:inherit;font-size:13px;padding:9px 12px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;background:white;color:inherit;cursor:pointer;margin:4px 4px 4px 0}.service-editor .primary{background:var(--editor-accent,#ff6f15);border-color:var(--editor-accent,#ff6f15);font-weight:600}.service-editor button:disabled{opacity:.55;cursor:default}.service-editor [aria-current]{background:#fff4e9;border-left:3px solid #ff6f15}.service-editor fieldset{border:0;padding:0;min-width:0}.service-editor .entry,.service-editor .confirmation{padding:14px;border:1px solid var(--editor-border,#dbe0e8);border-radius:8px;margin:14px 0}.service-editor .confirmation{background:#fff4e9}.service-editor pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:250px;overflow:auto}.service-preview{border:1px solid var(--editor-border,#dbe0e8);padding:16px;margin:16px 0}.readiness-list{padding-left:22px}.readiness-list li{margin:8px 0}.form-groups{display:flex;flex-wrap:wrap;gap:4px}.service-editor :is(input,textarea,select,button):focus-visible{outline:2px solid #ff6f15;outline-offset:3px}@media(max-width:780px){.service-editor-layout{grid-template-columns:1fr}.service-editor{padding:14px}.service-editor header{flex-direction:column}}
.service-actions{display:flex;flex-wrap:wrap;gap:8px;position:sticky;top:0;z-index:2;background:white;padding:8px 0}
.service-publication{display:grid;gap:8px}.service-publication button{justify-self:start}.service-public-actions{margin-top:8px}.service-public-actions a{margin-right:12px}
.service-list-status{display:block;color:#546171;font-size:12px;margin-top:3px}

.service-list{min-width:0}.list-tools{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0}.list-tools input[type=search]{flex:1;min-width:180px;width:auto}.list-tools select{width:auto;max-width:100%}.list-tools label{flex:1;min-width:160px;margin:0}.table-wrap{overflow:auto}table{width:100%;border-collapse:collapse;text-align:left}th,td{padding:10px;border-bottom:1px solid var(--editor-border,#dbe0e8);vertical-align:top}td small{display:block;color:#546171}td .row-title{border:0;background:transparent;padding:0;text-align:left;font-weight:600;text-decoration:underline;text-underline-offset:3px}details{margin:12px 0}summary{cursor:pointer;font-weight:600}.form-groups [aria-current]{background:#fff4e9;border-color:var(--editor-accent,#ff6f15)}
.excel-match{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;padding:8px 0;border-top:1px solid var(--editor-border)}
</style>
