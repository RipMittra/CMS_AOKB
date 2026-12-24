<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useNotificationSource } from "~/composables/useNotifications.js"
import {apiRequest} from '../../../../api/index.js'
import PaidPriceList from '../../../Blocks/domain/service-catalog/PaidPriceList.vue'
const state=ref(null),error=ref(''),notice=ref(''),busy=ref(false),q=ref(''),filter=ref('pending'),group=ref(''),flag=ref(''),offset=ref(0)
useTransportErrorSource(error)
useNotificationSource(notice, "info")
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
const eligible=computed(()=>filtered.value.filter(row=>row.decision==='pending'&&onlyRecognition(row)))
const remainingEligible=computed(()=>eligible.value.filter(row=>!selectedIds.value.includes(row.id)))
const publicationIssues=computed(()=>{
 const issues=[]
 if(!items.value.length)issues.push('Загрузите исходные строки прейскуранта.')
 const pending=items.value.filter(row=>row.decision==='pending').length
 if(pending)issues.push(`Примите решение по ${pending} строкам.`)
 if(!items.value.some(row=>row.decision==='include'))issues.push('В перечне должна быть хотя бы одна включённая услуга.')
 if(items.value.some(row=>row.decision==='include'&&row.flags?.length&&!row.reviewed))issues.push('Подтвердите включённые строки с замечаниями.')
 if(!draft.value.nsi_version_available)issues.push('Проверьте доступность выбранной редакции НСИ.')
 if(!draft.value.valid_from)issues.push('Укажите подтверждённую дату действия.')
 if(!draft.value.checked_on)issues.push('Укажите дату сверки с документом.')
 if(!draft.value.approval_note?.trim())issues.push('Укажите реквизиты утверждения.')
 if(metadataDirty.value)issues.push('Сохраните изменения реквизитов.')
 return issues
})
const metadataDirty=computed(()=>Object.keys(metadata.value).some(k=>metadata.value[k]!==String(draft.value[k]??'')))
const revisionQuery=computed(()=>'?revision='+state.value?.revision)
const decisionsUrl=computed(()=>'/api/cms/paid-services/decisions/'+revisionQuery.value)
const pdfBase=computed(()=>editing.value?'/api/cms/paid-services/rows/'+encodeURIComponent(editing.value.id)+'/pdf/'+revisionQuery.value:'')
const pdfUrl=computed(()=>pdfBase.value&&shownPdfPage.value?pdfBase.value+'&page='+encodeURIComponent(shownPdfPage.value):'')
watch([q,filter,group,flag],()=>{offset.value=0})
function selectEligible(){selectedIds.value=[...selectedIds.value,...remainingEligible.value.slice(0,100-selectedIds.value.length).map(row=>row.id)];batchVerified.value=false}
function clearSelection(){selectedIds.value=[];batchVerified.value=false}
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
 <p class="workspace-hint">Сверяйте строки с Excel и PDF. Сохранённые решения остаются в черновике до публикации.</p>
 <p v-if="error" role="alert" class="cms-context-error">{{error}}</p>
 <button type="button" :disabled="!!editing||metadataDirty" @click="load"><UIcon name="i-tabler-refresh" aria-hidden="true" /> Загрузить черновик</button>
 <p v-if="state&&!items.length">Исходные файлы ещё не загружены в этот черновик.</p>
 <template v-if="items.length">
  <div class="review-summary"><span>НСИ {{draft.nsi_version_name}}</span><span>Всего <strong>{{items.length}}</strong></span><span>Ожидают <strong>{{items.filter(x=>x.decision==='pending').length}}</strong></span><span>Включены <strong>{{items.filter(x=>x.decision==='include').length}}</strong></span><span>Исключены <strong>{{items.filter(x=>x.decision==='exclude').length}}</strong></span><a :href="decisionsUrl" title="Выгрузить ведомость решений CSV" aria-label="Выгрузить ведомость решений CSV"><UIcon name="i-tabler-download" aria-hidden="true" /> CSV</a></div>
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
   <p v-if="pdfError" role="alert" class="cms-context-error">Не удалось загрузить страницу. Проверьте номер или откройте исходный PDF.</p>
   <img v-if="pdfUrl" :key="pdfUrl" :src="pdfUrl" :alt="'Исходный прейскурант, страница '+shownPdfPage" class="pdf-page" @error="pdfError=true" />
   <details v-if="editing.review_history?.length"><summary>История решений этой строки</summary><ol><li v-for="(record,i) in editing.review_history" :key="i">{{record.at}} · {{record.after?.decision==='include'?'Включить':'Исключить'}} · {{record.after?.reason}}</li></ol></details>
   <h4>Подтверждённые значения для перечня</h4>
   <label>Наименование<input v-model="changes.title" maxlength="500" /></label><label>Исходная группа / уточнённая группа<input v-model="changes.group" maxlength="1000" /></label><label>Стоимость из документа<input v-model="changes.amount" inputmode="decimal" maxlength="30" /></label>
   <p>Правка здесь сохраняется в черновике строки. Исходная строка Excel и оригинал PDF не изменяются.</p>
   <h4>Соответствие в НСИ {{draft.nsi_version_name}}</h4>
   <p v-if="selected"><strong>{{selected.code}} · {{selected.name}}</strong> <button @click="selected=null">Изменить сопоставление</button></p>
   <template v-else><label>Найти в версии НСИ этого черновика<input v-model="nsiQuery" maxlength="200" @keydown.enter.prevent="searchNsi(0)" /></label><button :disabled="nsiBusy" @click="searchNsi(0)">Найти запись</button><p v-if="nsiError" role="alert" class="cms-context-error">{{nsiError}}</p><p v-if="nsiBusy" role="status">Поиск…</p>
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
   <div class="batch-toolbar"><button type="button" :disabled="!!editing||!remainingEligible.length||selectedIds.length>=100" @click="selectEligible"><UIcon name="i-tabler-checklist" aria-hidden="true" /> Выбрать до 100 подходящих</button><button type="button" :disabled="!selectedIds.length" @click="clearSelection">Снять выбор</button><span>Подходят в подборке: {{eligible.length}} · Выбрано: {{selectedIds.length}} из 100</span></div>
   <label>Общее основание сверки<textarea v-model="batchReason" maxlength="2000" /></label><label><input v-model="batchVerified" type="checkbox" /> Я сверил(а) каждую выбранную строку с исходным Excel и PDF</label>
   <button :disabled="!!editing||!selectedIds.length||!batchVerified||!batchReason.trim()" @click="action({action:'review_batch',ids:selectedIds,source_verified:true,reason:batchReason})">Сохранить принятие выбранных строк</button>
  </details>
  <article v-for="row in visible" :key="row.id" class="review-row">
   <div class="review-row-main"><label v-if="row.decision==='pending'&&onlyRecognition(row)" class="review-select" :title="'Выбрать для принятия после сверки: '+row.title"><input v-model="selectedIds" type="checkbox" :value="row.id" :disabled="selectedIds.length>=100&&!selectedIds.includes(row.id)" :aria-label="'Выбрать для принятия после сверки: '+row.title" @change="batchVerified=false" /></label><strong>{{row.code||'Код не указан'}} · {{row.title}}</strong><button class="review-open" type="button" :disabled="!!editing" :title="'Сверить строку и оригинал: '+row.title" :aria-label="'Сверить строку и оригинал: '+row.title" @click="begin(row)"><UIcon name="i-tabler-arrow-right" aria-hidden="true" /></button></div>
   <div class="review-row-meta"><span>{{row.group||'Группа не указана'}}</span><span>{{row.amount||'Сумма требует исправления'}} {{row.amount?'₽':''}}</span><span class="decision" :class="'decision--'+row.decision">{{({pending:'Ожидает решения',include:'Включена',exclude:'Исключена'})[row.decision]}}</span><span>Excel {{row.source_row}} · PDF {{row.source_page||'—'}}</span></div>
   <p v-if="row.flags?.length" class="review-row-note">{{(row.flags??[]).map(x=>flagNames[x]||'Требуется сверка').join('; ')}}</p><p v-if="row.nsi_name" class="review-row-note">НСИ: {{row.public_code||row.code}} · {{row.nsi_name}}</p><p v-if="row.reason" class="review-row-note">Решение: {{row.reason}}</p>
  </article>
  <nav aria-label="Страницы очереди сверки"><button :disabled="offset===0||!!editing" @click="offset-=50">Назад</button><button :disabled="offset+50>=filtered.length||!!editing" @click="offset+=50">Далее</button></nav>
  <button @click="showPreview=!showPreview"><UIcon :name="showPreview?'i-tabler-eye-off':'i-tabler-eye'" aria-hidden="true" /> {{showPreview?'Скрыть':'Показать'}} черновой вид</button>
  <p v-if="showPreview">Это рабочий просмотр, включая строки, которые ещё ожидают решения. Он не подтверждает их готовность к публикации.</p>
  <PaidPriceList v-if="showPreview" :how-to="false" :snapshot="{...draft,items:items.filter(x=>x.decision!=='exclude')}" />
  <details open><summary>Готовность к публикации перечня</summary><p>Публикация перечня не изменяет цены в прейскуранте и не публикует карточки услуг.</p><ul v-if="publicationIssues.length" class="publication-issues"><li v-for="issue in publicationIssues" :key="issue">{{issue}}</li></ul><p v-else role="status">Условия публикации выполнены. Подтвердите сверку перед публикацией.</p><button :disabled="!!editing||publicationIssues.length>0" @click="action({action:'publish',verified:true})">Опубликовать проверенную редакцию перечня</button></details>
 </template>
</fieldset></section></template>
<style scoped>
.paid-workspace{display:grid;gap:1rem;padding:1.5rem;min-width:0}fieldset{border:0;min-width:0;padding:0}label{display:grid;gap:.4rem;margin:.75rem 0}label:has(input[type=checkbox]){display:flex;align-items:flex-start}input,textarea,select,button{font:inherit;padding:.6rem;border:1px solid #aebccd;border-radius:6px;max-width:100%}input:not([type=checkbox]),textarea,select{width:100%;box-sizing:border-box}article,details,.review{padding:1rem;margin:1rem 0;border:1px solid #dbe5ec;border-radius:8px;overflow-wrap:anywhere}summary{cursor:pointer}button{cursor:pointer;margin:.25rem}textarea{min-height:5rem}.filters{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:1rem}.source-table{overflow:auto;max-height:24rem}table{border-collapse:collapse;min-width:70rem}th,td{padding:.5rem;border:1px solid #dbe5ec;text-align:left;vertical-align:top;max-width:22rem}.selected-source{background:#fff1df}.pdf-page{display:block;width:100%;max-width:1000px;height:auto;margin:1rem 0}.nsi-result{display:block;width:100%;text-align:left}.review{background:var(--editor-canvas,#f7f8fa)}
.paid-workspace :is(input,textarea,select,button){border-color:var(--editor-border);border-radius:var(--editor-radius-sm);color:var(--editor-ink);background:var(--editor-surface)}
.paid-workspace :is(article,details,.review),.paid-workspace :is(th,td){border-color:var(--editor-border)}
.paid-workspace button:focus-visible,.paid-workspace :is(input,textarea,select,summary):focus-visible{outline:2px solid var(--editor-focus);outline-offset:2px}
.paid-workspace button:disabled{opacity:.5;cursor:default}
.batch-toolbar{display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin:8px 0}.batch-toolbar span{color:var(--editor-ink-soft);font-size:12px}.publication-issues{margin:8px 0;padding-left:22px;color:var(--editor-danger)}
.paid-workspace{gap:10px;padding:16px 24px;font-size:14px;line-height:1.45}.paid-workspace h2{margin:0;font-size:20px}.paid-workspace h3{font-size:16px}.paid-workspace p{margin:4px 0}.workspace-hint{max-width:76ch;color:var(--editor-ink-soft)}
.paid-workspace :is(input,textarea,select,button){min-height:36px;padding:7px 10px}.paid-workspace button{display:inline-flex;align-items:center;justify-content:center;gap:6px;margin:2px}.paid-workspace .filters{gap:10px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}.paid-workspace .filters label{margin:0}
.review-summary{display:flex;align-items:center;flex-wrap:wrap;gap:6px 16px;padding:10px 12px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);background:var(--editor-canvas)}.review-summary a{display:inline-flex;align-items:center;gap:5px;margin-left:auto}
.paid-workspace .review-row{padding:10px 12px;margin:4px 0;border-radius:var(--editor-radius-sm)}.review-row-main{display:flex;align-items:center;gap:8px;min-width:0}.review-row-main strong{flex:1;min-width:0;line-height:1.35}.paid-workspace .review-select{margin:0}.review-select input{margin:0}.paid-workspace .review-open{display:inline-flex;align-items:center;justify-content:center;flex:none;width:34px;min-height:34px;padding:4px;margin:0}.review-row-meta{display:flex;flex-wrap:wrap;gap:4px 16px;margin:4px 0 0;color:var(--editor-ink-soft);font-size:12px}.paid-workspace .review-row-note{margin:3px 0 0;color:var(--editor-ink-soft);font-size:12px}.decision{font-weight:600}.decision--include{color:#26734c}.decision--exclude{color:var(--editor-danger)}
@media(max-width:720px){.paid-workspace{padding:12px}.review-summary a{margin-left:0}}
</style>
