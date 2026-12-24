<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useNotificationSource } from "~/composables/useNotifications.js"
import { createUuid } from '../../../../shared/cryptoCompat.js'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { apiRequest } from '../../../../api/index.js'
import NsiServicePicker from '../nsi/NsiServicePicker.vue'

const props=defineProps({locked:Boolean,reviewJob:String})
const emit=defineEmits(['blocked','changed'])
const api='/cms/price-workspace/'
const revisions=ref([]), rev=ref(null), items=ref([]), total=ref(0), offset=ref(0), next=ref(null)
const revOffset=ref(0),revNext=ref(null), canWrite=ref(false),canConfirm=ref(false)
const q=ref(''),kind=ref(''),busy=ref(false),error=ref(''),notice=ref(''),pending=ref(null)
useTransportErrorSource(error)
useNotificationSource(notice, "info")
const panel=ref(''),form=ref(null),nsi=ref(null),mode=ref('nsi'),verified=ref(false)
const jobs=ref([]),jobsNext=ref(null),job=ref(null),jobRows=ref([]),jobOffset=ref(0),jobNext=ref(null),jobFilter=ref('pending')
const file=ref(null),baseId=ref(''),docs=ref([]),docsNext=ref(null)
const row=ref(null),positionId=ref(''),positionOptions=ref([]),positionQuery=ref(''),positionOffset=ref(0),positionNext=ref(null)
const reason=ref(''),dirty=ref(false),approvedDoc=ref(null),fingerprint=ref(''),batchSelected=ref([]),batchVerified=ref(false)
const replacement=ref(null),replaceVerified=ref(false)
const sourcePage=ref(''),pageVerified=ref(false),manualNumber=ref('')
const pdfJob=computed(()=>['pdf','scanned_pdf'].includes(job.value?.source_type))
const pageInfos=computed(()=>job.value?.diagnostics?.pages||[])
const allPagesVerified=computed(()=>!pdfJob.value||(pageInfos.value.length>0&&pageInfos.value.every(p=>p.reviewed)))
const processing=computed(()=>['uploaded','processing'].includes(job.value?.status))
const pageUrl=n=>'/api/cms/price-workspace/imports/'+job.value.id+'/pages/'+n+'/'
const disabled=computed(()=>props.locked||busy.value||!!pending.value)
watch(()=>busy.value||!!pending.value||dirty.value,v=>emit('blocked',v),{flush:'sync'})
const editable=computed(()=>canWrite.value&&rev.value&&!rev.value.confirmed)
function clear(){error.value='';notice.value=''}
function close(){replacement.value=null;replaceVerified.value=false;fingerprint.value='';panel.value='';form.value=null;row.value=null;nsi.value=null;verified.value=false;dirty.value=false;reason.value=''}
function changed(){dirty.value=true;verified.value=false}
function resetVerification(event){if(event.target.type!=='checkbox')verified.value=false}
async function request(path, options){return apiRequest(api+path,options)}
async function action(fn){
 if(disabled.value)return
 busy.value=true;clear()
 try{await fn()}catch(e){error.value=e.message}finally{busy.value=false}
}
async function loadRevisions(start=0, append=false){
 const result=await request('revisions/?offset='+start)
 revisions.value=append?[...revisions.value,...result.items]:result.items
 revOffset.value=start;revNext.value=result.next_offset;canWrite.value=result.can_write;canConfirm.value=result.can_confirm
 if(rev.value){const updated=revisions.value.find(r=>r.id===rev.value.id);if(updated)rev.value=updated}
}
async function loadItems(start=0){
 if(!rev.value)return
 const data=await request('revisions/'+rev.value.id+'/items/?'+new URLSearchParams({q:q.value,type:kind.value,offset:start}))
 items.value=data.items;total.value=data.total;offset.value=start;next.value=data.next_offset;rev.value=data.revision
}
async function selectRevision(r){await action(async()=>{close();job.value=null;rev.value=r;q.value='';kind.value='';await loadItems()})}
async function loadDocs(start=0){
 const data=await apiRequest('/documents/?limit=50&offset='+start)
 docs.value=start?[...docs.value,...data.results]:data.results
 docsNext.value=data.next?start+50:null
}
function metadata(r=null,copy=false){return {title:copy?(r.title+' — новая редакция').slice(0,300):r?.title||'',source_url:r?.source_url||'',valid_from:copy?'':r?.valid_from||'',valid_until:copy?'':r?.valid_until||'',document_id:copy?null:r?.document_id||null}}
function showMeta(p,r=null){action(async()=>{close();panel.value=p;form.value=metadata(r,p==='copy');dirty.value=true;await loadDocs()})}
function metaBody(){return {...form.value,valid_from:form.value.valid_from||null,valid_until:form.value.valid_until||null,document_id:form.value.document_id||null}}
function openItem(item=null){
 close();panel.value=item?'edit':'add';row.value=item;nsi.value=item?.nsi||null
 form.value={service_type:item?.service_type||'medical',title:item?.title||'',code:item?.code||'',amount:item?.amount||'',unit:item?.unit||''}
 mode.value=item?'manual':'nsi';dirty.value=true
}
function setMode(v){mode.value=v;nsi.value=null;form.value.service_type='medical';changed()}
function setType(){nsi.value=null;changed()}
function pick(v){nsi.value=v;if(v&&mode.value==='nsi')form.value.title=v.name;changed()}
function fields(){
 if(['review','missing'].includes(panel.value)){
   const {title,code,amount,unit}=form.value
   return {title,code,unit,amount:String(amount).trim().replace(',','.')}
 }
 return {...form.value,nsi_id:form.value.service_type==='medical'?nsi.value?.id||null:null,amount:String(form.value.amount).trim().replace(',','.')}}
function enqueue(path,method,body,after){
 pending.value={path,method,body:{operation_id:createUuid(),...body},after};send()
}
async function send(){
 if(busy.value||props.locked||!pending.value)return
 busy.value=true;clear();const req=pending.value
 try{
  const result=await request(req.path,{method:req.method,body:JSON.stringify(req.body)})
  pending.value=null;close();notice.value='Изменения сохранены.';emit('changed')
  await req.after(result)
 }catch(e){error.value=e.message;if(e.status>=400&&e.status<500&&e.status!==401&&e.code!=='operation_in_progress')pending.value=null}
 finally{busy.value=false}
}
async function refreshRevision(data){
 if(data.revision)rev.value=data.revision
 await loadRevisions();await loadItems()
}
function saveMeta(){
 const body=metaBody()
 if(panel.value==='commit'){
  enqueue('imports/'+job.value.id+'/commit/','POST',{...body,expected_revision:job.value.import_revision,verified:verified.value},async data=>{job.value=null;rev.value=data.revision;await loadRevisions();await loadItems()})
 }else if(panel.value==='meta'){
  enqueue('revisions/'+rev.value.id+'/','PATCH',{...body,expected_revision:rev.value.draft_revision},async data=>{rev.value=data;await refreshRevision({})})
 }else{
  enqueue('revisions/','POST',{...body,...(panel.value==='copy'?{base_id:rev.value.id}:{})},async data=>{rev.value=data;await refreshRevision({})})
 }
}
function saveItem(){
 const body={...fields(),expected_revision:rev.value.draft_revision}
 enqueue(panel.value==='edit'?'items/'+row.value.id+'/':'revisions/'+rev.value.id+'/items/',panel.value==='edit'?'PATCH':'POST',body,refreshRevision)
}
function deleteItem(){
 enqueue('items/'+row.value.id+'/','DELETE',{expected_revision:rev.value.draft_revision},refreshRevision)
}
function confirmRevision(){
 enqueue('revisions/'+rev.value.id+'/confirm/','POST',{expected_revision:rev.value.draft_revision,verified:verified.value,review_fingerprint:fingerprint.value,...(replacement.value&&replaceVerified.value?{supersedes_id:replacement.value.id}:{})},async data=>{rev.value=data;await refreshRevision({})})
}
async function loadJobs(start=0){const data=await request('imports/?offset='+start);jobs.value=start?[...jobs.value,...data.items]:data.items;jobsNext.value=data.next_offset}
async function loadJobRows(start=0,selectedId=job.value.id){
 batchSelected.value=[];batchVerified.value=false;pageVerified.value=false
 const data=await request('imports/'+selectedId+'/rows/?'+new URLSearchParams({state:jobFilter.value,offset:start,limit:30,...(sourcePage.value?{source_page:sourcePage.value}:{})}))
 job.value=data.job;jobRows.value=data.items;jobOffset.value=start;jobNext.value=data.next_offset
}
function showImports(){action(async()=>{close();job.value=null;panel.value='imports';await loadJobs()})}
function showUpload(){action(async()=>{close();
 panel.value='upload';baseId.value=rev.value?.confirmed?rev.value.id:'';file.value=null;approvedDoc.value=null;dirty.value=true;await loadDocs()})}
async function upload(){
 await action(async()=>{
  const data=new FormData();data.append('file',file.value);if(baseId.value)data.append('base_revision_id',baseId.value);if(approvedDoc.value)data.append('document_id',approvedDoc.value)
  job.value=await request('imports/',{method:'POST',body:data})
  close();sourcePage.value='';jobFilter.value='pending';await loadJobRows()
 })
}
function selectJob(j){action(async()=>{close();job.value=null;sourcePage.value='';jobFilter.value='pending';await loadJobRows(0,j.id)})}
async function loadPositions(start=0){
 if(!job.value.base_revision_id)return
 const data=await request('revisions/'+job.value.base_revision_id+'/items/?'+new URLSearchParams({q:positionQuery.value,offset:start,limit:20}))
 positionOptions.value=data.items.filter(r=>r.position_id);positionOffset.value=start;positionNext.value=data.next_offset
}
function openRow(r){
 close();row.value=r;panel.value='review';mode.value='manual';dirty.value=true
 form.value={title:r.title,code:r.code,amount:r.amount||'',unit:r.unit,service_type:r.service_type||'medical'}
 positionId.value=r.selected_position_id||'';positionQuery.value=r.code;positionOptions.value=[];positionNext.value=null
}
function openMissing(){
 close();panel.value='missing';mode.value='manual';dirty.value=true;manualNumber.value=''
 row.value={source_page:Number(sourcePage.value),candidate_position_id:null,selected_position_id:null}
 form.value={title:'',code:'',amount:'',unit:'',service_type:'medical'}
 positionId.value='';positionQuery.value='';positionOptions.value=[];positionNext.value=null
}
function addMissing(){
 enqueue('imports/'+job.value.id+'/rows/add/','POST',{...fields(),position_id:positionId.value||null,
  source_page:Number(sourcePage.value),source_row:manualNumber.value?Number(manualNumber.value):null,
  expected_revision:job.value.import_revision,verified:verified.value},async data=>{job.value=data.job;await loadJobRows()})
}
function verifyPage(){
 enqueue('imports/'+job.value.id+'/pages/'+sourcePage.value+'/verify/','POST',
 {expected_revision:job.value.import_revision,verified:pageVerified.value},async data=>{job.value=data;await loadJobRows()})
}
function retryImport(){
 enqueue('imports/'+job.value.id+'/retry/','POST',{expected_revision:job.value.import_revision},
 async data=>{job.value=data;sourcePage.value='';await loadJobRows()})
}
function reviewRow(exclude=false){
 const body={expected_revision:job.value.import_revision,row_revision:row.value.row_revision,
  verified:verified.value,action:exclude?'exclude':'verify',...(exclude?{reason:reason.value}:{...fields(),position_id:positionId.value||null})}
 enqueue('import-rows/'+row.value.id+'/review/','POST',body,async data=>{job.value=data.job;await loadJobRows(0)})
}
function showCommit(){action(async()=>{close();panel.value='commit';form.value=metadata();form.value.document_id=job.value.diagnostics.approved_document_id||null;dirty.value=true;await loadDocs()})}
function openConfirm(){action(async()=>{
  const data=await request('revisions/'+rev.value.id+'/confirm/')
  close();rev.value=data.revision;fingerprint.value=data.review_fingerprint;replacement.value=data.replacement;panel.value='confirm';dirty.value=true
})}
function batchToggle(r,selected){batchSelected.value=selected?[...batchSelected.value,r.id]:batchSelected.value.filter(id=>id!==r.id);batchVerified.value=false}
function verifyBatch(){
 const rows=jobRows.value.filter(r=>batchSelected.value.includes(r.id)).map(r=>({id:r.id,row_revision:r.row_revision}))
 enqueue('imports/'+job.value.id+'/verify-batch/','POST',{expected_revision:job.value.import_revision,rows,verified:batchVerified.value},async data=>{job.value=data;await loadJobRows()})
}

let poll
watch(()=>props.reviewJob,id=>{if(id&&!dirty.value)selectJob({id})})
onMounted(()=>{
 action(async()=>{await loadRevisions();if(props.reviewJob){await loadJobRows(0,props.reviewJob);return}rev.value=revisions.value.find(r=>r.current)||revisions.value[0]||null;await loadItems()})
 poll=setInterval(()=>{if(processing.value&&!disabled.value&&!dirty.value)action(()=>loadJobRows())},5000)
})
onUnmounted(()=>clearInterval(poll))
</script>
<template>
 <section class="price-workspace">
  <header><div><h2>Прейскурант</h2><p>Цены из утверждённых документов АОКБ</p></div>
    <div class="actions">
      <button v-if="canWrite" class="primary" :disabled="disabled||dirty" @click="showMeta('new')"><UIcon name="i-tabler-plus" aria-hidden="true" /> Новая редакция</button>
      <button :disabled="disabled||dirty" @click="showImports"><UIcon name="i-tabler-history" aria-hidden="true" /> Импорт и история</button>
    </div>
  </header>
  <p v-if="error" class="error cms-context-error" role="alert">{{error}}</p>
  <p v-if="busy" role="status">Обработка…</p>
  <button v-if="pending" :disabled="busy||locked" @click="send">Повторить тот же запрос</button>
  <template v-if="!job && !['imports','upload'].includes(panel)">
   <div class="actions">
    <label class="grow">Редакция<select :value="rev?.id||''" :disabled="disabled||dirty" @change="selectRevision(revisions.find(r=>r.id===$event.target.value))">
      <option value="" disabled>Выберите редакцию</option>
      <option v-for="r in revisions" :key="r.id" :value="r.id">{{r.title}} · {{r.current?'Действует':r.confirmed?'Подтверждена':'Черновик'}}</option>
    </select></label>
    <button v-if="revNext!==null" :disabled="disabled||dirty" @click="action(()=>loadRevisions(revNext,true))">Ещё редакции</button>
    <button :disabled="disabled||dirty" @click="action(async()=>{await loadRevisions();await loadItems()})"><UIcon name="i-tabler-refresh" aria-hidden="true" /> Обновить</button>
   </div>
   <template v-if="rev">
    <div class="revision">
     <div><strong>{{rev.title}}</strong><p>{{rev.valid_from||'Дата не указана'}} — {{rev.effective_until||rev.valid_until||'без окончания'}} · {{rev.count}} позиций</p>
     <a :href="rev.source_url" target="_blank" rel="noopener noreferrer">Официальный источник</a></div>
     <div class="actions">
      <button v-if="editable" :disabled="disabled||dirty" @click="showMeta('meta',rev)">Настройки</button>
      <button v-if="canWrite&&rev.confirmed" :disabled="disabled||dirty" @click="showMeta('copy',rev)">Создать обновление</button>
      <button v-if="editable&&canConfirm" :disabled="disabled||dirty" @click="openConfirm">Подтвердить</button>
     </div>
    </div>
    <div class="actions">
     <label class="grow">Поиск<input v-model="q" maxlength="200" placeholder="Название, код или ID НСИ" :disabled="disabled||dirty" @keyup.enter="action(()=>loadItems())"></label>
     <label>Тип<select v-model="kind" :disabled="disabled||dirty" @change="action(()=>loadItems())"><option value="">Все</option><option value="medical">Медицинские</option><option value="nonmedical">Немедицинские</option><option value="legacy">Требуют уточнения</option></select></label>
     <button :disabled="disabled||dirty" @click="action(()=>loadItems())"><UIcon name="i-tabler-search" aria-hidden="true" /> Найти</button>
     <button v-if="editable" class="primary" :disabled="disabled||dirty" @click="openItem()"><UIcon name="i-tabler-plus" aria-hidden="true" /> Добавить</button>
    </div>
    <div class="table-wrap"><table><thead><tr><th>Название</th><th>ID НСИ</th><th>Код услуги</th><th>Стоимость, ₽</th></tr></thead>
     <tbody><tr v-for="i in items" :key="i.id">
       <td><button v-if="editable" class="link" :disabled="disabled||dirty" @click="openItem(i)">{{i.title}}</button><span v-else>{{i.title}}</span><small v-if="!i.service_type">Требует уточнения</small></td>
       <td>{{i.nsi?.external_id??'—'}}</td><td>{{i.code||'—'}}</td><td class="money">{{i.amount}}</td>
     </tr></tbody></table><p v-if="!items.length">Нет позиций.</p></div>
    <div class="actions"><span>{{total?offset+1:0}}–{{offset+items.length}} из {{total}}</span><button :disabled="disabled||dirty||offset===0" @click="action(()=>loadItems(Math.max(0,offset-50)))">Назад</button><button :disabled="disabled||dirty||next===null" @click="action(()=>loadItems(next))">Далее</button></div>
   </template>
  </template>
  <template v-if="panel==='imports'">
   <div class="actions"><h3>Импорт прейскуранта</h3><button v-if="canWrite" :disabled="disabled" @click="showUpload">Загрузить Excel / CSV</button><button :disabled="disabled" @click="close">К прейскуранту</button></div>
   <table><thead><tr><th>Импорт</th><th>Строки</th><th>Осталось проверить</th></tr></thead><tbody><tr v-for="j in jobs" :key="j.id"><td><button class="link" :disabled="disabled" @click="selectJob(j)">{{j.filename||j.source_type}} · {{j.status}}</button></td><td>{{j.total}}</td><td>{{j.remaining}}</td></tr></tbody></table>
   <button v-if="jobsNext!==null" :disabled="disabled" @click="action(()=>loadJobs(jobsNext))">Ещё импорты</button>
  </template>
  <template v-if="job">
   <div class="revision"><div><h3>Проверка импорта</h3><p>{{job.total-job.remaining}} из {{job.total}} обработано</p><a :href="'/api/cms/price-workspace/imports/'+job.id+'/source/'">Скачать исходный файл</a></div>
   <div class="actions"><button :disabled="disabled||dirty" @click="showImports">История</button><button v-if="canWrite&&job.status==='review'" :disabled="disabled||dirty||job.remaining!==0||!allPagesVerified" class="primary" @click="showCommit">Создать черновую редакцию</button></div></div>
   <div v-if="processing" class="form"><p>PDF ожидает обработки или распознаётся: {{job.progress}}%</p><progress :value="job.progress" max="100"></progress><button :disabled="disabled" @click="action(()=>loadJobRows())">Обновить статус</button><small>Если прогресс не меняется, проверьте запуск price-worker.</small></div>
   <div v-else-if="job.status==='failed'" class="form"><p role="alert" class="cms-context-error">{{job.diagnostics.processing_error||'Обработка не завершена.'}}</p><button v-if="canWrite" :disabled="disabled" @click="retryImport">Повторить обработку</button></div>
   <template v-else>
   <div v-if="pdfJob&&pageInfos.length" class="form">
    <strong>Сверка полноты PDF: {{pageInfos.filter(p=>p.reviewed).length}} из {{pageInfos.length}} страниц</strong>
    <label>Страница оригинала<select v-model="sourcePage" :disabled="disabled||dirty" @change="action(()=>loadJobRows())"><option value="">Все страницы</option><option v-for="p in pageInfos" :key="p.page" :value="String(p.page)">Страница {{p.page}} — {{p.reviewed?'проверена':p.status==='extracted'?p.rows+' кандидатов':'требует ручного восстановления'}}</option></select></label>
    <template v-if="sourcePage">
     <a :href="pageUrl(sourcePage)" target="_blank" rel="noopener noreferrer">Открыть оригинальную страницу в полном размере</a>
     <details><summary>Посмотреть страницу</summary><img :src="pageUrl(sourcePage)" class="pdf-preview" alt="Исходная страница PDF" loading="lazy"></details>
     <div v-if="canWrite&&job.status==='review'" class="actions"><button :disabled="disabled||dirty" @click="openMissing">+ Добавить пропущенную позицию</button></div>
     <template v-if="canWrite&&job.status==='review'&&!pageInfos.find(p=>String(p.page)===sourcePage)?.reviewed">
      <label class="check"><input v-model="pageVerified" type="checkbox" :disabled="disabled||dirty">Все строки страницы сверены, пропущенные позиции добавлены, лишние исключены.</label>
      <button :disabled="disabled||dirty||!pageVerified" @click="verifyPage">Подтвердить полноту страницы</button>
     </template>
    </template>
   </div>
   <label>Позиции<select v-model="jobFilter" :disabled="disabled||dirty" @change="action(()=>loadJobRows())"><option value="pending">Непроверенные</option><option value="all">Все</option></select></label>
   <div class="table-wrap"><table><thead><tr><th v-if="canWrite&&job.status==='review'&&!job.base_revision_id&&!pdfJob">Выбор</th><th>Название / код</th><th>Цена</th><th>Проверка</th></tr></thead>
   <tbody><tr v-for="r in jobRows" :key="r.id"><td v-if="canWrite&&job.status==='review'&&!job.base_revision_id&&!pdfJob"><input v-if="r.batch_eligible" type="checkbox" :aria-label="'Выбрать: '+r.title" :checked="batchSelected.includes(r.id)" :disabled="disabled||dirty" @change="batchToggle(r,$event.target.checked)"></td><td><button v-if="canWrite&&job.status==='review'" class="link" :disabled="disabled||dirty" @click="openRow(r)">{{r.title||r.raw_title||'Без названия'}}</button><span v-else>{{r.title}}</span><small>{{r.code}} · строка {{r.source_row||'—'}} · стр. PDF {{r.source_page||'—'}}</small></td><td>{{r.amount??'—'}}</td><td>{{r.status==='verified'?'Проверена':r.status==='excluded'?'Исключена':r.status==='imported'?'Импортирована':'Требует проверки'}}</td></tr></tbody></table></div>
   <div v-if="batchSelected.length" class="form"><p>Выбрано строк: {{batchSelected.length}}. Только позиции без замечаний и без сопоставления прежней редакции.</p><label class="check"><input v-model="batchVerified" type="checkbox" :disabled="disabled||dirty">Каждую выбранную строку сверил с утверждённым документом</label><button :disabled="disabled||dirty||!batchVerified" @click="verifyBatch">Подтвердить выбранные</button></div>
   <div class="actions"><button :disabled="disabled||dirty||jobOffset===0" @click="action(()=>loadJobRows(Math.max(0,jobOffset-30)))">Назад</button><button :disabled="disabled||dirty||jobNext===null" @click="action(()=>loadJobRows(jobNext))">Далее</button></div>
   </template>
  </template>
  <section v-if="panel==='upload'" class="form">
   <h3>Загрузка прейскуранта</h3><p>Поддерживаются XLSX, UTF-8 CSV и PDF до 20 МиБ. Скан распознаётся локально; результат обязательно сверяется с оригиналом.</p>
   <fieldset :disabled="disabled"><label>Excel, CSV или PDF<input type="file" accept=".xlsx,.csv,.pdf" @change="file=$event.target.files[0]||null"></label>
    <label>Предыдущая редакция для сопоставления<select v-model="baseId"><option value="">Первый импорт / без сравнения</option><option v-for="r in revisions.filter(r=>r.confirmed)" :key="r.id" :value="r.id">{{r.title}}</option></select></label>
    <button v-if="docsNext!==null" @click="action(()=>loadDocs(docsNext))">Ещё документы</button>
    <div class="actions"><button class="primary" :disabled="!file" @click="upload">Обработать</button><button @click="close">Отмена</button></div>
   </fieldset>
  </section>
  <section v-if="['new','meta','copy','commit'].includes(panel)" class="form">
   <h3>{{panel==='meta'?'Настройки редакции':'Новая редакция'}}</h3>
   <fieldset :disabled="disabled" @input="resetVerification">
    <label>Название<input v-model="form.title" maxlength="300"></label>
    <label>Официальный источник (HTTPS АОКБ)<input v-model="form.source_url" type="url" maxlength="2048"></label>
    <div class="actions"><label>Начало действия<input v-model="form.valid_from" type="date"></label><label>Окончание действия<input v-model="form.valid_until" type="date"></label></div>
    <button v-if="docsNext!==null" @click="action(()=>loadDocs(docsNext))">Ещё документы</button>
    <label v-if="panel==='commit'" class="check"><input v-model="verified" type="checkbox">Все включённые позиции и полнота документа проверены</label>
    <div class="actions"><button class="primary" :disabled="!form.title.trim()||(panel==='commit'&&!verified)" @click="saveMeta">Сохранить</button><button @click="close">Отмена</button></div>
   </fieldset>
  </section>
  <section v-if="['add','edit','review','missing'].includes(panel)" class="form" :class="{'review-form':['review','missing'].includes(panel)}">
   <h3>{{panel==='missing'?'Добавить пропущенную позицию':panel==='review'?'Проверка позиции':panel==='edit'?'Изменить позицию':'Добавить позицию'}}</h3>
   <div v-if="['review','missing'].includes(panel)" class="review-source">
   <div v-if="panel==='review'" class="original"><strong>Исходные данные</strong><p>{{row.raw_title}} · {{row.raw_code}} · {{row.raw_amount}}</p><p>Лист {{row.source_sheet||'CSV'}}, строка {{row.source_row}}, страница PDF {{row.source_page||'—'}}</p><p>{{row.raw_group}}</p><p>{{row.flags.join('; ')}}</p><a v-if="job.approved_document_url" :href="job.approved_document_url+(row.source_page?'#page='+row.source_page:'')" target="_blank" rel="noopener noreferrer">Открыть страницу утверждённого PDF</a></div>
   <div v-if="['review','missing'].includes(panel)&&row.source_page&&(pdfJob||job.approved_document_url)" class="original">
    <a :href="pageUrl(row.source_page)" target="_blank" rel="noopener noreferrer">Оригинал, страница {{row.source_page}}</a>
    <template v-if="row.source_bbox&&row.id"><a :href="'/api/cms/price-workspace/import-rows/'+row.id+'/preview/'" target="_blank" rel="noopener noreferrer">Фрагмент строки (в полном размере)</a><img class="pdf-preview row-fragment" :src="'/api/cms/price-workspace/import-rows/'+row.id+'/preview/'" alt="Увеличенный фрагмент строки"></template>
    <details><summary>Вся страница</summary><div class="page-view"><img :src="pageUrl(row.source_page)" alt="Страница исходного PDF"><span v-if="row.source_bbox" class="row-marker" :style="{left:row.source_bbox[0]*100+'%',top:row.source_bbox[1]*100+'%',width:(row.source_bbox[2]-row.source_bbox[0])*100+'%',height:(row.source_bbox[3]-row.source_bbox[1])*100+'%'}"></span></div></details>
   </div>
   </div>
   <fieldset :disabled="disabled" @input="resetVerification">
    <label v-if="panel==='missing'">Номер позиции по документу (если указан)<input v-model="manualNumber" inputmode="numeric" pattern="[0-9]*"></label>
    <div v-if="panel==='add'" class="actions"><button :class="{primary:mode==='nsi'}" @click="setMode('nsi')">Из НСИ</button><button :class="{primary:mode==='manual'}" @click="setMode('manual')">Вручную</button></div>
    <label v-if="['review','missing'].includes(panel)">Код из документа (необязательно)<input v-model="form.code" maxlength="100"></label>
    <template v-else>
    <label v-if="mode==='manual'">Тип<select v-model="form.service_type" @change="setType"><option value="medical">Медицинская</option><option value="nonmedical">Немедицинская</option></select></label>
    <NsiServicePicker v-if="form.service_type==='medical'" :model-value="nsi" :disabled="disabled" @update:model-value="pick"/>
    <label v-else>Локальный код<input v-model="form.code" maxlength="100"></label>
    </template>
    <label>Наименование<input v-model="form.title" maxlength="500"></label>
    <label>Стоимость, ₽<input v-model="form.amount" inputmode="decimal"></label>
    <details><summary>Дополнительно</summary><label>Единица измерения<input v-model="form.unit" maxlength="100"></label></details>
    <template v-if="['review','missing'].includes(panel)&&job.base_revision_id">
      <label>Постоянная позиция предыдущей редакции<select v-model="positionId"><option value="">Новая позиция</option><option v-if="row.candidate_position_id" :value="row.candidate_position_id">Предложенное совпадение (проверьте)</option><option v-if="row.selected_position_id&&row.selected_position_id!==row.candidate_position_id" :value="row.selected_position_id">Ранее выбранная позиция</option><option v-for="p in positionOptions" :key="p.position_id" :value="p.position_id">{{p.title}} · {{p.code}} · {{p.amount}}</option></select></label>
      <div class="actions"><input v-model="positionQuery" placeholder="Найти прежнюю позицию"><button @click="action(()=>loadPositions())">Найти</button><button v-if="positionNext!==null" @click="action(()=>loadPositions(positionNext))">Далее</button></div>
    </template>
    <label v-if="['review','missing'].includes(panel)" class="check"><input v-model="verified" type="checkbox">Наименование, код и стоимость сверены с оригиналом</label>
    <div class="actions"><button class="primary" :disabled="!form.title.trim()||!form.amount||(!['review','missing'].includes(panel)&&form.service_type==='medical'&&!nsi)||(['review','missing'].includes(panel)&&!verified)" @click="panel==='missing'?addMissing():panel==='review'?reviewRow():saveItem()">{{['review','missing'].includes(panel)?'Подтвердить строку':'Сохранить'}}</button><button @click="close">Отмена</button><button v-if="panel==='edit'" @click="panel='delete'">Удалить</button></div>
    <details v-if="panel==='review'"><summary>Исключить строку</summary><label>Причина<input v-model="reason" maxlength="2000"></label><button :disabled="!reason.trim()||!verified" @click="reviewRow(true)">Подтвердить исключение</button></details>
   </fieldset>
  </section>
  <section v-if="panel==='delete'" class="form"><h3>Удалить {{row.title}}?</h3><p>Только из черновой редакции.</p><div class="actions"><button :disabled="disabled" @click="deleteItem">Удалить</button><button :disabled="disabled" @click="close">Отмена</button></div></section>
  <section v-if="panel==='confirm'" class="form">
   <h3>Подтверждение редакции</h3><p>После подтверждения редакция неизменяема. Замена возможна только по утверждённому документу.</p>
   <label class="check"><input v-model="verified" type="checkbox" :disabled="disabled">Все цены, позиции, полнота и период сверены с утверждённым PDF</label>
   <label v-if="replacement" class="check"><input v-model="replaceVerified" type="checkbox" :disabled="disabled">По утверждённому документу редакция «{{replacement.title}}» заменяется с {{replacement.effective_from}} и больше не применяется после этой даты.</label>
   <div class="actions"><button class="primary" :disabled="disabled||!verified||(replacement&&!replaceVerified)" @click="confirmRevision">Подтвердить редакцию</button><button :disabled="disabled" @click="close">Отмена</button></div>
  </section>
 </section>
</template>
<style scoped>
.price-workspace{display:grid;gap:16px;font-size:14px;color:var(--editor-ink);min-width:0}
header,.revision,.actions{display:flex;align-items:end;justify-content:space-between;gap:8px;flex-wrap:wrap}
h2,h3,p{margin:0}header p,.revision p,small{color:var(--editor-muted,#667085)}small{display:block}
.grow{flex:1;min-width:180px}.revision,.form,.original{padding:14px;border:1px solid var(--editor-border,#dbe0e8);border-radius:8px}
.form,fieldset,label{display:grid;gap:8px}fieldset{border:0;padding:0;min-width:0}.check{display:flex;align-items:start}
button,input:not([type=checkbox]),select{font:inherit;color:inherit;background:var(--editor-surface,#fff);border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;padding:8px;box-sizing:border-box;min-width:0}
button{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:36px;cursor:pointer}button:disabled{opacity:.5;cursor:default}.primary{background:var(--editor-accent,#ff6f15);border-color:var(--editor-accent,#ff6f15);font-weight:600}
.link{border:0;padding:0;background:transparent;text-align:left;text-decoration:underline;text-underline-offset:3px}
.table-wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;text-align:left}th,td{border-bottom:1px solid var(--editor-border,#dbe0e8);padding:10px 8px;vertical-align:top}th{font-weight:600}.money{white-space:nowrap;font-variant-numeric:tabular-nums}.error{color:#b42318}
.pdf-preview{display:block;width:100%;height:auto}.page-view{position:relative;width:100%;line-height:0}.page-view img{width:100%;height:auto}.row-marker{position:absolute;border:2px solid #d97706;background:#ffb00022;box-sizing:border-box;pointer-events:none}
.review-source{display:grid;gap:8px;align-content:start;min-width:0}.row-fragment{border:1px solid var(--editor-border,#dbe0e8);margin:8px 0}.review-form h3{grid-column:1/-1}
.price-workspace :is(button,input,select):focus-visible{outline:2px solid var(--editor-focus);outline-offset:2px}
.price-workspace .primary{border-radius:var(--editor-radius-sm);color:var(--editor-ink)}
@media(min-width:1000px){.review-form{grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);align-items:start}.review-form fieldset{align-content:start}}
</style>