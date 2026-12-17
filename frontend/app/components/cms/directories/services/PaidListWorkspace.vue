<script setup>
import {apiRequest} from '../../../../api/index.js'
import PaidPriceList from '../../../Blocks/domain/service-catalog/PaidPriceList.vue'
const state=ref(null),error=ref(''),notice=ref(''),busy=ref(false),q=ref(''),filter=ref('pending'),group=ref(''),flag=ref(''),offset=ref(0)
const editing=ref(null),selected=ref(null),reason=ref(''),showPreview=ref(false),source=ref(null),sourceVerified=ref(false)
const pdfPage=ref(''),shownPdfPage=ref(''),pdfError=ref(false),nsiQuery=ref(''),nsiItems=ref([]),nsiOffset=ref(0),nsiNext=ref(null),nsiBusy=ref(false),nsiError=ref('')
let nsiSearchToken=0
const selectedIds=ref([]),batchVerified=ref(false),batchReason=ref('')
const changes=ref({title:'',group:'',amount:''}),metadata=ref({valid_from:'',checked_on:'',approval_note:''})
const flagNames={missing_code:'Нет кода',code_not_found:'Код не найден в НСИ',ambiguous_nsi_code:'Несколько записей НСИ с этим кодом',duplicate_tariff_code:'Повторяющийся код прейскуранта',name_mismatch:'Название отличается от НСИ',source_recognition_review:'Нужна сверка распознавания',missing_group:'Не указана группа',invalid_amount:'Некорректная сумма'}
const draft=computed(()=>state.value?.draft??{})
const items=computed(()=>draft.value.items??[])
const normalize=value=>String(value??'').toLocaleLowerCase('ru').replaceAll('ё','е').trim()
const onlyRecognition=row=>Boolean(row.nsi_id)&&!(row.flags??[]).some(x=>x!=='source_recognition_review')
const groups=computed(()=>[...new Set(items.value.map(x=>x.group))])
const issues=computed(()=>Object.keys(flagNames).filter(key=>items.value.some(x=>(x.flags??[]).includes(key))))
const filtered=computed(()=>items.value.filter(x=>(filter.value==='all'||x.decision===filter.value)&&(!group.value||(group.value==='__empty'?!x.group:x.group===group.value))&&(!flag.value||(flag.value==='only_recognition'?onlyRecognition(x):(x.flags??[]).includes(flag.value)))&&(!q.value||normalize([x.code,x.public_code,x.title,x.nsi_name,x.group].join(' ')).includes(normalize(q.value)))))
const visible=computed(()=>filtered.value.slice(offset.value,offset.value+50))
const metadataDirty=computed(()=>Object.keys(metadata.value).some(k=>metadata.value[k]!==String(draft.value[k]??'')))
const revisionQuery=computed(()=>'?revision='+state.value?.revision)
const decisionsUrl=computed(()=>'/api/cms/paid-services/decisions/'+revisionQuery.value)
const pdfBase=computed(()=>editing.value?'/api/cms/paid-services/rows/'+encodeURIComponent(editing.value.id)+'/pdf/'+revisionQuery.value:'')
const pdfUrl=computed(()=>pdfBase.value&&shownPdfPage.value?pdfBase.value+'&page='+encodeURIComponent(shownPdfPage.value):'')
watch([q,filter,group,flag],()=>{offset.value=0;selectedIds.value=[];batchVerified.value=false})
defineExpose({hasUnsaved:()=>busy.value||Boolean(editing.value)||metadataDirty.value})
async function load(){
 if(state.value&&(editing.value||metadataDirty.value)){error.value='Сначала сохраните или явно отмените текущие правки.';return}
 busy.value=true;error.value=''
 try{state.value=await apiRequest('/cms/paid-services/');resetMetadata()}catch(e){error.value=e.message}finally{busy.value=false}
}
function resetMetadata(){metadata.value={valid_from:draft.value.valid_from??'',checked_on:draft.value.checked_on??'',approval_note:draft.value.approval_note??''}}
async function action(data){
 busy.value=true;error.value='';notice.value=''
 try{
  state.value=await apiRequest('/cms/paid-services/',{method:'POST',body:JSON.stringify({...data,expected_revision:state.value.revision})})
  nsiSearchToken++;editing.value=null;source.value=null;selectedIds.value=[];batchVerified.value=false
  offset.value=Math.min(offset.value,Math.max(0,Math.floor((filtered.value.length-1)/50)*50))
  notice.value=data.action==='publish'?'Опубликована проверенная версия списка.':'Решение сохранено в черновике. Опубликованные цены и страницы не изменены.'
 }catch(e){error.value=e.message}finally{busy.value=false}
}
async function begin(row){
 if(editing.value){error.value='Завершите или закройте текущую строку.';return}
 nsiSearchToken++;nsiOffset.value=0;nsiNext.value=null
 editing.value=row;selected.value=row.nsi_id?{id:row.nsi_id,name:row.nsi_name,code:row.public_code||row.code}:null
 reason.value=row.reason||'';changes.value={title:row.title,group:row.group,amount:row.amount}
 source.value=null;sourceVerified.value=false;pdfError.value=false;shownPdfPage.value='';pdfPage.value='';nsiItems.value=[];nsiQuery.value=row.code||'';nsiError.value=''
 busy.value=true;error.value=''
 try{
  source.value=await apiRequest('/cms/paid-services/rows/'+encodeURIComponent(row.id)+'/source/'+revisionQuery.value)
  const number=String(source.value.source_page??'')
  if(/^[1-9]\d*$/.test(number)){pdfPage.value=number;shownPdfPage.value=number}
 }catch(e){error.value=e.message}finally{busy.value=false}
}
function review(decision){action({action:'review',id:editing.value.id,decision,nsi_id:selected.value?.id,reason:reason.value,source_verified:sourceVerified.value,changes:changes.value})}
function closeReview(){nsiSearchToken++;editing.value=null;source.value=null;nsiBusy.value=false}
async function searchNsi(start=0){
 const token=++nsiSearchToken,rowId=editing.value?.id,revision=state.value.revision
 nsiBusy.value=true;nsiError.value=''
 try{
  const result=await apiRequest('/cms/paid-services/nsi/'+revisionQuery.value+'&q='+encodeURIComponent(nsiQuery.value)+'&offset='+start)
  if(token!==nsiSearchToken||editing.value?.id!==rowId||state.value.revision!==revision)return
  nsiItems.value=result.items;nsiOffset.value=start;nsiNext.value=result.next_offset
 }catch(e){if(token===nsiSearchToken)nsiError.value=e.message}finally{if(token===nsiSearchToken)nsiBusy.value=false}
}
function showPdf(){if(!/^[1-9]\d*$/.test(pdfPage.value)){error.value='Укажите номер страницы PDF.';return}shownPdfPage.value=pdfPage.value;pdfError.value=false}
onMounted(load)
</script>
<template><section class="paid-workspace"><fieldset :disabled="busy">
 <h2>Сверка НСИ и прейскуранта</h2>
 <p>Проверяйте строки по группам и замечаниям. Оригиналы Excel/PDF сохраняются отдельно от исправлений. Первичный и повторный приём остаются разными строками. Сохранение решений не публикует список или цены.</p>
 <p v-if="error" role="alert">{{error}}</p><p v-if="notice" role="status">{{notice}}</p>
 <button type="button" :disabled="!!editing||metadataDirty" @click="load">Загрузить сохранённый черновик</button>
 <p v-if="state&&!items.length">Исходные файлы ещё не загружены в этот черновик.</p>
 <template v-if="items.length">
  <p>НСИ {{draft.nsi_version_name}} · Всего {{items.length}} · Ожидают решения {{items.filter(x=>x.decision==='pending').length}} · Включены {{items.filter(x=>x.decision==='include').length}} · Исключены {{items.filter(x=>x.decision==='exclude').length}}</p>
  <a :href="decisionsUrl">Выгрузить актуальную ведомость решений CSV</a>
  <details><summary>Реквизиты редакции и даты</summary>
   <p>Дата загрузки не подтверждает дату действия или дату содержательной сверки. Заполните только сведения, подтверждённые документом.</p>
   <label>Подтверждённая дата действия<input v-model="metadata.valid_from" type="date" /></label>
   <label>Дата последней сверки<input v-model="metadata.checked_on" type="date" /></label>
   <label>Реквизиты утверждения и основание дат<textarea v-model="metadata.approval_note" maxlength="2000" /></label>
   <button @click="action({action:'metadata',...metadata})">Сохранить реквизиты в черновике</button><button @click="resetMetadata">Отменить правки реквизитов</button>
  </details>
  <div class="filters">
   <label>Найти код, название или группу<input v-model="q" type="search" maxlength="200" /></label>
   <label>Группа<select v-model="group"><option value="">Все группы</option><option v-for="name in groups" :key="name||'__empty'" :value="name||'__empty'">{{name||'Без группы'}} ({{items.filter(x=>x.group===name).length}})</option></select></label>
   <label>Тип замечания<select v-model="flag"><option value="">Все замечания</option><option value="only_recognition">Только сверка распознавания, код и название совпали</option><option v-for="key in issues" :key="key" :value="key">{{flagNames[key]}} ({{items.filter(x=>(x.flags??[]).includes(key)).length}})</option></select></label>
   <label>Решение<select v-model="filter"><option value="pending">Ожидают решения</option><option value="include">Включены</option><option value="exclude">Исключены</option><option value="all">Все строки</option></select></label>
  </div>
  <section v-if="editing" class="review" aria-label="Сверка выбранной строки">
   <h3>{{editing.code}} · {{editing.title}}</h3><p>Excel: строка {{editing.source_row}}. Страница PDF по данным импорта: {{editing.source_page||'не указана'}}.</p>
   <p v-if="editing.recognition_note">Замечание распознавания: {{editing.recognition_note}}</p>
   <div v-if="source" class="source-table"><table><caption>Фрагмент исходного Excel, выбранная строка выделена</caption><thead><tr><th>Строка</th><th v-for="(header,i) in source.headers" :key="i">{{header}}</th></tr></thead><tbody><tr v-for="row in source.rows" :key="row.number" :class="{'selected-source':row.selected}"><th>{{row.number}}</th><td v-for="(cell,i) in row.values" :key="i">{{cell??'—'}}</td></tr></tbody></table></div>
   <label>Номер страницы PDF<input v-model="pdfPage" type="text" inputmode="numeric" /></label><button @click="showPdf">Показать страницу</button>
   <p>Показывается целая страница оригинала; автоматическая подсветка строки не выполняется. При необходимости укажите другую страницу вручную.</p>
   <a :href="pdfBase+'&download=1'">Скачать исходный PDF для сверки</a>
   <p v-if="pdfError" role="alert">Не удалось загрузить страницу. Проверьте номер или откройте исходный PDF.</p>
   <img v-if="pdfUrl" :key="pdfUrl" :src="pdfUrl" :alt="'Исходный прейскурант, страница '+shownPdfPage" class="pdf-page" @error="pdfError=true" />
   <details v-if="editing.review_history?.length"><summary>История решений этой строки</summary><ol><li v-for="(record,i) in editing.review_history" :key="i">{{record.at}} · {{record.after?.decision==='include'?'Включить':'Исключить'}} · {{record.after?.reason}}</li></ol></details>
   <h4>Подтверждённые значения для перечня</h4>
   <label>Наименование<input v-model="changes.title" maxlength="500" /></label><label>Исходная группа / уточнённая группа<input v-model="changes.group" maxlength="1000" /></label><label>Стоимость из документа<input v-model="changes.amount" inputmode="decimal" maxlength="30" /></label>
   <p>Правка здесь сохраняется в черновике строки. Исходная строка Excel и оригинал PDF не изменяются.</p>
   <h4>Соответствие в НСИ {{draft.nsi_version_name}}</h4>
   <p v-if="selected"><strong>{{selected.code}} · {{selected.name}}</strong> <button @click="selected=null">Изменить сопоставление</button></p>
   <template v-else><label>Найти в версии НСИ этого черновика<input v-model="nsiQuery" maxlength="200" @keydown.enter.prevent="searchNsi(0)" /></label><button :disabled="nsiBusy" @click="searchNsi(0)">Найти запись</button><p v-if="nsiError" role="alert">{{nsiError}}</p><p v-if="nsiBusy" role="status">Поиск…</p>
    <button v-for="row in nsiItems" :key="row.id" class="nsi-result" @click="selected=row">{{row.code}} · {{row.name}}</button><button :disabled="nsiBusy||nsiOffset===0" @click="searchNsi(Math.max(0,nsiOffset-20))">Предыдущие записи НСИ</button><button :disabled="nsiBusy||nsiNext===null" @click="searchNsi(nsiNext)">Следующие записи НСИ</button>
   </template>
   <label>Причина решения / основание исправления<textarea v-model="reason" maxlength="2000" /></label>
   <label><input v-model="sourceVerified" type="checkbox" /> Я сверил(а) код, наименование, группу и сумму этой строки с Excel и PDF</label>
   <button :disabled="!selected||!sourceVerified||!reason.trim()||!source" @click="review('include')">Включить с выбранным сопоставлением и исправлениями</button>
   <button :disabled="!reason.trim()" @click="review('exclude')">Исключить с указанной причиной</button><button @click="closeReview">Закрыть без сохранения</button>
  </section>
  <p role="status">В подборке {{filtered.length}}; показаны {{filtered.length?offset+1:0}}–{{Math.min(offset+50,filtered.length)}}.</p>
  <details><summary>Принять выбранные строки после сверки ({{selectedIds.length}})</summary>
   <p>Доступно только для однозначных совпадений кода и названия без иных замечаний, кроме распознавания. Выберите строки чекбоксами ниже. Дубли и расхождения требуют индивидуального решения.</p>
   <label>Общее основание сверки<textarea v-model="batchReason" maxlength="2000" /></label><label><input v-model="batchVerified" type="checkbox" /> Я сверил(а) каждую выбранную строку с исходным Excel и PDF</label>
   <button :disabled="!!editing||!selectedIds.length||!batchVerified||!batchReason.trim()" @click="action({action:'review_batch',ids:selectedIds,source_verified:true,reason:batchReason})">Сохранить принятие выбранных строк</button>
  </details>
  <article v-for="row in visible" :key="row.id">
   <label v-if="onlyRecognition(row)"><input v-model="selectedIds" type="checkbox" :value="row.id" /> Выбрать для принятия после сверки</label>
   <strong>{{row.code||'Код не указан'}} · {{row.title}}</strong><p>{{row.group||'Группа не указана'}} · {{row.amount||'Сумма требует исправления'}} {{row.amount?'₽':''}}</p>
   <p>Состояние: {{({pending:'Ожидает решения',include:'Включена в черновой перечень',exclude:'Исключена из перечня'})[row.decision]}}</p>
   <p>{{(row.flags??[]).map(x=>flagNames[x]||'Требуется сверка').join('; ')}}</p><p v-if="row.nsi_name">НСИ: {{row.public_code||row.code}} · {{row.nsi_name}}</p><p>Excel: строка {{row.source_row}} · PDF: {{row.source_page||'страница не указана'}}</p>
   <p v-if="row.reason">Решение: {{row.reason}}</p><button :disabled="!!editing" @click="begin(row)">Сверить строку и оригинал</button>
  </article>
  <nav aria-label="Страницы очереди сверки"><button :disabled="offset===0||!!editing" @click="offset-=50">Назад</button><button :disabled="offset+50>=filtered.length||!!editing" @click="offset+=50">Далее</button></nav>
  <button @click="showPreview=!showPreview">{{showPreview?'Скрыть':'Показать'}} черновой вид не исключённых позиций</button>
  <p v-if="showPreview">Это рабочий просмотр, включая строки, которые ещё ожидают решения. Он не подтверждает их готовность к публикации.</p>
  <PaidPriceList v-if="showPreview" :how-to="false" :snapshot="{...draft,items:items.filter(x=>x.decision!=='exclude')}" />
  <details><summary>Отдельная публикация списка</summary><p>Все спорные строки должны иметь решение. Версия НСИ, дата действия, дата сверки и реквизиты утверждения должны быть приняты. Дата импорта не подставляется. Публикация изменяет цены только отдельным действием.</p><button :disabled="!!editing||metadataDirty||items.some(x=>x.decision==='pending')||!draft.valid_from||!draft.checked_on||!draft.approval_note" @click="action({action:'publish',verified:true})">Опубликовать проверенную редакцию перечня</button></details>
 </template>
</fieldset></section></template>
<style scoped>
.paid-workspace{display:grid;gap:1rem;padding:1.5rem;min-width:0}fieldset{border:0;min-width:0;padding:0}label{display:grid;gap:.4rem;margin:.75rem 0}label:has(input[type=checkbox]){display:flex;align-items:flex-start}input,textarea,select,button{font:inherit;padding:.6rem;border:1px solid #aebccd;border-radius:6px;max-width:100%}input:not([type=checkbox]),textarea,select{width:100%;box-sizing:border-box}article,details,.review{padding:1rem;margin:1rem 0;border:1px solid #dbe5ec;border-radius:8px;overflow-wrap:anywhere}summary{cursor:pointer}button{cursor:pointer;margin:.25rem}textarea{min-height:5rem}.filters{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:1rem}.source-table{overflow:auto;max-height:24rem}table{border-collapse:collapse;min-width:70rem}th,td{padding:.5rem;border:1px solid #dbe5ec;text-align:left;vertical-align:top;max-width:22rem}.selected-source{background:#fff1df}.pdf-page{display:block;width:100%;max-width:1000px;height:auto;margin:1rem 0}.nsi-result{display:block;width:100%;text-align:left}.review{background:var(--editor-canvas,#f7f8fa)}
</style>
