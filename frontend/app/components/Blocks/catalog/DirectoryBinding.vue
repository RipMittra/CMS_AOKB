<script setup>
import { computed, inject, ref } from 'vue'
import { apiRequest } from '../../../api/index.js'
import { directoryRecord, directoryChanges, localUnitChanges, sameUnitContent } from '../../../shared/blocks/medicalDirectory.js'
import { validDirectoryLink } from '../../../shared/blocks/directoryLink.js'
import DirectoryPublication from '../../cms/directories/medical/DirectoryPublication.vue'
import DirectoryPublishedSource from './DirectoryPublishedSource.vue'
import DirectorySourceInfo from '../../cms/directories/medical/DirectorySourceInfo.vue'
const props = defineProps({block:{type:Object,required:true},departmentPicker:Boolean})
const editor = inject('catalogEditor',null)
const busy=ref(false), error=ref(''), notice=ref(''), query=ref(''), items=ref([]), selected=ref('')
const loaded=ref(false), hasMore=ref(false), comparison=ref(null), confirmCreate=ref(false)
const importReview=ref(null)
const linked=computed(()=>Boolean(props.block.settings?.directoryId))
const root=computed(()=>props.block.type==='catalog')
const department=computed(()=>props.departmentPicker || props.block.type==='catalogDetail')
const parentCenter=computed(()=>editor?.context.value.entry?.settings?.directoryId)
const eligible=computed(()=>!department.value || Boolean(parentCenter.value))
const noun=computed(()=>department.value ? 'отделение' : 'центр')
const endpoint=block=>'/cms/medical-'+(block.type==='catalogEntry'?'centers':'departments')+'/'+block.settings.directoryId+'/'
const collection=()=>department.value ? '/cms/medical-centers/'+parentCenter.value+'/departments/' : '/cms/medical-centers/'
const userKey=()=>localStorage.getItem('aokb-cms-user') || 'session'
const key=()=> 'aokb-unit-write-'+userKey()+'-'+props.block.type+'-block-'+props.block.id
const legacyKey=()=> 'aokb-unit-write-'+userKey()+'-'+props.block.type+'-'+props.block.settings?.directoryId
function pendingRequest(){const value=localStorage.getItem(key()) || (linked.value && localStorage.getItem(legacyKey()));return value?JSON.parse(value):null}
const hasPending=ref(false)
try {hasPending.value=!root.value && !props.departmentPicker && Boolean(pendingRequest())}catch{error.value='Не удалось прочитать незавершённое сохранение. Сохраните страницу перед продолжением.'}
const remoteChanges=computed(()=>comparison.value ? localUnitChanges(directoryRecord(comparison.value.record)) : null)
const currentChanges=computed(()=>root.value || props.departmentPicker ? null : localUnitChanges(props.block))
const status=computed(()=>!linked.value?'Только на этой странице':!comparison.value?'Связано с общим справочником':comparison.value.record.draft_revision>props.block.settings.directoryRevision?'Общая запись изменилась':sameUnitContent(currentChanges.value,remoteChanges.value)?'Совпадает с общей записью':'Есть местные изменения')
function preview(changes){return (changes?.content.blocks ?? []).map(row=>{const data=row.data ?? {};return data.description || (data.descriptionHtml || '').replace(/<[^>]*>/g,' ') || data.text || data.title || row.name || row.type}).join('\n\n')}
function ensure(scope,id,before){if(editor.scope.value!==scope || !editor.getRecord(id) || (before && JSON.stringify(editor.getRecord(id))!==before))throw new Error('Страница или текст изменились. Повторите сравнение; ваши правки сохранены.')}
async function list(){busy.value=true;error.value='';importReview.value=null;try{
 const result=await apiRequest(collection()+'?q='+encodeURIComponent(query.value))
 if(!Array.isArray(result?.items)||result.items.some(row=>!row||typeof row.title!=='string'||!validDirectoryLink({directoryId:row.id,directoryRevision:row.draft_revision})))throw new Error('Не удалось прочитать список.')
 items.value=result.items;hasMore.value=result.has_more===true;loaded.value=true;selected.value=''
}catch(e){error.value=e.message}finally{busy.value=false}}
async function choose(){const id=selected.value,scope=editor.scope.value,localId=props.block.id,before=JSON.stringify(editor.getRecord(localId));if(!items.value.some(row=>row.id===id))return
 busy.value=true;error.value='';try{
 const record=await apiRequest('/cms/medical-'+(department.value?'departments':'centers')+'/'+id+'/')
 if(record?.id!==id)throw new Error('Получена другая запись.')
 ensure(scope,localId,before)
 if(root.value||props.departmentPicker) {directoryRecord(record);importReview.value={record,before,scope,localId}}
 else {directoryRecord(record);comparison.value={record,before,scope}}
 }catch(e){error.value=e.message}finally{busy.value=false}}
function confirmImport(){error.value='';try{
 const review=importReview.value
 if(!review || review.localId!==props.block.id)throw new Error('Место добавления изменилось. Повторите выбор.')
 ensure(review.scope,review.localId,review.before)
 editor.importFromDirectory(review.localId,review.record)
 importReview.value=null
 notice.value='Запись добавлена в черновик страницы. Общий справочник не изменён. Проверьте источники и подготовку к публикации.'
 }catch(e){error.value=e.message}}
async function compare(){const block=editor.getRecord(props.block.id),scope=editor.scope.value,before=JSON.stringify(block);busy.value=true;error.value='';try{
 const record=await apiRequest(endpoint(block));ensure(scope,block.id,before)
 if(record?.id!==block.settings.directoryId)throw new Error('Связь записи изменилась.')
 directoryRecord(record);comparison.value={record,before,scope}
 }catch(e){error.value=e.message}finally{busy.value=false}}
function accept(useSource){error.value='';try{
 const result=comparison.value;ensure(result.scope,props.block.id,result.before)
 editor.bindToDirectory(props.block.id,result.record,useSource)
 comparison.value=null;notice.value=useSource?'Вариант справочника применён к странице. Сохраните страницу.':'Ваш текст оставлен на странице; связь установлена. Общая запись не изменена.'
 }catch(e){error.value=e.message}}
async function save(create=false){const block=editor.getRecord(props.block.id),scope=editor.scope.value,storageKey=key(),oldKey=legacyKey();if(!block)return
 busy.value=true;error.value='';notice.value='';try{
 let request=pendingRequest()
 if(request?.operation_id)request={method:'PATCH',url:endpoint(block),payload:request}
 if(!request){request=create?{method:'POST',url:collection(),payload:{operation_id:crypto.randomUUID(),client_id:crypto.randomUUID(),...localUnitChanges(block)}}:{method:'PATCH',url:endpoint(block),payload:{operation_id:crypto.randomUUID(),expected_revision:block.settings.directoryRevision,changes:directoryChanges(block)}}
 localStorage.setItem(storageKey,JSON.stringify(request))}
 const allowedUrl=/^\/cms\/medical-centers\/(?:[0-9a-f-]{36}\/(?:departments\/)?)?$|^\/cms\/medical-departments\/[0-9a-f-]{36}\/$/i
 if(!allowedUrl.test(request.url)||!['POST','PATCH'].includes(request.method))throw new Error('Некорректный адрес незавершённого запроса.')
 hasPending.value=true
 const record=await apiRequest(request.url,{method:request.method,body:JSON.stringify(request.payload)})
 ensure(scope,block.id)
 if(request.method==='POST')editor.bindToDirectory(block.id,record,false)
 else editor.directorySaved(block.id,record)
 localStorage.removeItem(storageKey);localStorage.removeItem(oldKey);hasPending.value=false;comparison.value=null;confirmCreate.value=false
 notice.value='Общие сведения сохранены. Сохраните страницу отдельно. Публикации не изменились.'
 }catch(e){error.value=e.message;if([400,404].includes(e.status)||e.code==='revision_conflict'){localStorage.removeItem(storageKey);localStorage.removeItem(oldKey);hasPending.value=false}}
 finally{busy.value=false}}
function detach(){try{editor.detachDirectory(props.block.id);comparison.value=null;notice.value='Текст остался на странице. Общие записи не изменены.'}catch(e){error.value=e.message}}
</script>

<template>
 <section v-if="editor" class="directory-binding" aria-label="Общий справочник">
  <template v-if="root || departmentPicker || !linked">
   <template v-if="!root && !departmentPicker"><strong class="record-status">{{ status }}</strong><p>Сейчас эта запись принадлежит только странице. Её можно связать с существующей общей записью или добавить в справочник.</p></template>
   <h3>{{ root?'Добавить существующий центр':departmentPicker?'Добавить существующее отделение':'Связать с существующей записью' }}</h3>
   <p v-if="root && !block.children?.length">Выберите центр из справочника и проверьте состав перед добавлением. Добавятся только показанные записи. Остальные центры и отделения можно добавлять постепенно.</p>
   <p v-if="!eligible">Сначала свяжите центр с общим справочником. Затем станут доступны его отделения.</p>
   <template v-else>
    <label :for="'directory-search-'+block.id+(departmentPicker?'-departments':'')">Поиск по названию</label>
    <input :id="'directory-search-'+block.id+(departmentPicker?'-departments':'')" v-model="query" maxlength="200" @keydown.enter.prevent="list" />
    <button type="button" class="editor-button editor-button--compact" :disabled="busy||hasPending" @click="list">{{ busy?'Загрузка…':'Найти в справочнике' }}</button>
    <template v-if="loaded">
     <label :for="'directory-choice-'+block.id+(departmentPicker?'-departments':'')">Выберите {{ noun }}</label>
     <select :id="'directory-choice-'+block.id+(departmentPicker?'-departments':'')" v-model="selected" :disabled="busy"><option value="" disabled>Выберите запись</option><option v-for="row in items" :key="row.id" :value="row.id">{{ row.title }}</option></select>
     <p v-if="!items.length">Подходящих записей нет.</p><p v-if="hasMore">Уточните поиск: показаны первые 200 записей.</p>
     <button type="button" class="editor-button" :disabled="busy||!selected||hasPending" @click="choose">{{ root?'Посмотреть состав центра':departmentPicker?'Посмотреть отделение':'Сравнить перед привязкой' }}</button>
    </template>
    <template v-if="!root && !departmentPicker">
     <button type="button" class="editor-button" :disabled="busy||hasPending" @click="confirmCreate=!confirmCreate">Создать общую запись из этого {{ department?'отделения':'центра' }}</button>
     <div v-if="confirmCreate" class="confirm"><p>Будет создана одна новая запись с вашим текстом. Проверьте, нет ли её уже в справочнике. Отделения центра создаются отдельно. Публикации не изменятся.</p><button type="button" class="editor-button" :disabled="busy" @click="save(true)">Создать запись и связать со страницей</button><button type="button" class="editor-button" @click="confirmCreate=false">Отмена</button></div>
    </template>
   </template>
  </template>
  <template v-else>
   <strong class="record-status">{{ status }}</strong>
   <p>Текст редактируется для этой страницы. Сохранение общих сведений — отдельное действие; другие страницы и публикации автоматически не меняются.</p>
   <p v-if="block.type==='catalogEntry'">Каждое отделение сохраняется отдельно от центра.</p>
   <button type="button" class="editor-button editor-button--primary" :disabled="busy" @click="save()">{{ hasPending?'Повторить сохранение':'Сохранить общие сведения' }}</button>
   <button type="button" class="editor-button" :disabled="busy||hasPending" @click="compare">Сравнить с общей записью</button>
   <button type="button" class="editor-button editor-button--quiet" :disabled="busy||hasPending" @click="detach">Оставить самостоятельную копию на странице</button>
   <details><summary>Сведения о связи</summary><p>Версия общей записи: {{ block.settings.directoryRevision }}.</p></details>
   <DirectoryPublication :key="block.settings.directoryId" :block="block" :disabled="busy || hasPending" />
   <DirectoryPublishedSource :key="'published-'+block.settings.directoryId" :block="block" :disabled="busy || hasPending" />
  </template>
  <template v-if="hasPending && !departmentPicker"><p>Сохранение не завершено. Повторится прежний запрос; ваши последующие правки останутся на странице.</p><button v-if="!linked" type="button" class="editor-button" :disabled="busy" @click="save()">Повторить сохранение</button></template>
  <section v-if="importReview" class="comparison" aria-label="Проверка состава перед добавлением">
   <h3>{{ importReview.record.title }}</h3>
   <p>{{ importReview.record.summary }}</p><p v-if="importReview.record.hours">Режим работы: {{ importReview.record.hours }}</p>
   <DirectorySourceInfo :record="importReview.record" />
   <template v-if="root">
    <p>Будет добавлен один центр. Отделений в выбранной записи справочника: {{ importReview.record.departments.length }}. Это состав текущего справочника, он может быть неполным.</p>
    <ul><li v-for="detail in importReview.record.departments" :key="detail.id"><strong>{{ detail.title }}</strong><p>{{ detail.summary }}</p><p v-if="detail.hours">Режим работы: {{ detail.hours }}</p><DirectorySourceInfo :record="detail" /></li></ul>
   </template>
   <p>Вы добавляете сохранённые общие сведения, включая черновые. Для публикации страницы потребуется утвердить и применить сведения отдельно для каждой связанной записи.</p>
   <button type="button" class="editor-button editor-button--primary" :disabled="busy||hasPending" @click="confirmImport">{{ root?'Добавить показанный центр и его отделения':'Добавить показанное отделение' }}</button>
   <button type="button" class="editor-button" :disabled="busy" @click="importReview=null">Закрыть без добавления</button>
  </section>
  <section v-if="comparison" class="comparison" aria-label="Сравнение вариантов">
   <h3>Выберите, какой текст оставить</h3>
   <div><strong>На этой странице</strong><p>{{ currentChanges.title }}</p><p>{{ currentChanges.summary }}</p><p v-if="currentChanges.hours">{{ currentChanges.hours }}</p><pre>{{ preview(currentChanges) }}</pre></div>
   <div><strong>В общем справочнике</strong><p>{{ remoteChanges.title }}</p><p>{{ remoteChanges.summary }}</p><p v-if="remoteChanges.hours">{{ remoteChanges.hours }}</p><pre>{{ preview(remoteChanges) }}</pre></div>
   <DirectorySourceInfo :record="comparison.record" />
   <p>Показывается текстовый обзор. Фото, таблицы и другие блоки входят в выбранный вариант целиком. Список отделений центра и ID текущего блока сохранятся.</p>
   <button type="button" class="editor-button" :disabled="busy||hasPending" @click="accept(false)">Оставить текст страницы и установить связь</button>
   <p>Общая запись не изменится. Чтобы передать ей свой вариант, используйте отдельное сохранение общих сведений.</p>
   <button type="button" class="editor-button" :disabled="busy||hasPending" @click="accept(true)">Взять вариант справочника</button>
   <button type="button" class="editor-button editor-button--quiet" @click="comparison=null">Закрыть без изменений</button>
  </section>
  <p v-if="error" role="alert">{{ error }}</p><p v-if="notice" role="status">{{ notice }}</p>
 </section>
</template>

<style scoped>
.directory-binding { display:grid; gap:8px; padding:12px; border:1px solid var(--editor-border); border-radius:var(--editor-radius-md); background:var(--editor-canvas); }
h3 { font-weight:650; font-size:14px; margin:0; }p,label,details { font-size:13px; margin:0; overflow-wrap:anywhere; }
input,select { width:100%; min-width:0; box-sizing:border-box; padding:8px; border:1px solid var(--editor-border); border-radius:6px; font:inherit; background:var(--editor-surface); }
[role=alert] { color:var(--editor-danger); }.record-status {font-size:13px;color:var(--editor-ink)}
.comparison,.confirm {display:grid;gap:8px;padding:10px;border:1px solid var(--editor-border);border-radius:6px;background:var(--editor-surface)}
.comparison pre {font:inherit;font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere;max-height:180px;overflow:auto}
.comparison>div {padding:8px;border:1px solid var(--editor-border);border-radius:6px}
</style>
