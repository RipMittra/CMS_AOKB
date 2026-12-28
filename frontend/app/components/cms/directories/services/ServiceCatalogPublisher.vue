<script setup>
import CatalogEntryDialog from './CatalogEntryDialog.vue'
import PublishedServiceList from '../../../Blocks/domain/service-catalog/PublishedServiceList.vue'
import NsiServicePicker from '../nsi/NsiServicePicker.vue'
import NsiDirectoryEditor from '../nsi/NsiDirectoryEditor.vue'
import { apiRequest } from '../../../../api/index.js'
import { useConfirmDialog } from '~/composables/useConfirmDialog.js'

const props=defineProps({view:String,active:Boolean,admin:Boolean})
const emit=defineEmits(['view','prices'])
const {ask}=useConfirmDialog()
const path='/cms/service-catalog/'
const publishedDialog=ref(null), previewOpen=ref(false)
function previewPublication(){
  previewOpen.value=true
  publishedDialog.value.showModal()
}
watch(()=>[props.view,props.active],()=>{
  publishedDialog.value?.close()
  previewOpen.value=false
})
const state=ref(null), busy=ref(false), loading=ref(false), error=ref(''), notice=ref('')
const version=ref(''), source=ref(''), file=ref(null), old=ref('')
const q=ref(''), offset=ref(0), kind=ref(''), filterGroup=ref(''), checked=ref([])
const editor=ref(null),structure=ref('empty'),decision=ref(''),decisionNote=ref(''),batchRecord=ref(null)
const catalogView=computed(()=>['groups','compare'].includes(props.view))
function openEntry(mode,row={}){
  editor.value={mode,row,source:source.value}
}
function savedEntry(sourceEdit){
  editor.value=null
  notice.value=sourceEdit?'Строка прейскуранта сохранена.':'Услуга сохранена в черновике справочника.'
  load(offset.value)
}
async function resolveSelection(){
  const titles={excluded:'Исключить из справочника',deferred:'Отложить',local:'Добавить как локальные без нормативного кода',link:'Связать с НСИ · '+batchRecord.value?.code}
  const payload={action:'decide',decision:decision.value,view:props.view,edition:state.value.edition,revision:state.value.revision,
    nsi:batchRecord.value?.id,note:decisionNote.value,ids:[...checked.value],all:all.value,filters:applied.value,count:state.value.count}
  const n=selection.value
  if(!await ask(titles[decision.value]+'? Выбрано строк: '+n+'. Изменится только черновик.'))return
  run(async()=>{
    await apiRequest(path,{method:'POST',body:JSON.stringify(payload)})
    notice.value='Решение сохранено. Обработано строк: '+n
    return offset.value
  })
}
const filterCategory=ref(''), target=ref(''), all=ref(false), editing=ref(null)
const tree=computed(()=>state.value?.tree||[])
const selection=computed(()=>all.value?state.value.count:checked.value.length)
const applied=ref({}), diff=ref(''), diffOffset=ref(0)
function showChanges(mode,start=0){
  diff.value=mode;diffOffset.value=start
  load(offset.value)
}
function browse(category='',group='',mode=''){
  filterCategory.value=category;filterGroup.value=group;kind.value=mode
  load()
}
function editNode(node,row,parent){
  editing.value={node,key:row?.id||0,name:row?.title||'',parent:parent||tree.value[0]?.id||''}
}
function saveNode(){
  const data={...editing.value,action:'structure',edition:state.value.edition,revision:state.value.revision}
  run(async()=>{
    await apiRequest(path,{method:'POST',body:JSON.stringify(data)})
    editing.value=null;target.value='';filterCategory.value='';filterGroup.value='';kind.value=''
    notice.value='Структура черновика сохранена. На сайте она изменится после публикации справочника.'
  })
}
function selectPage(value){
  all.value=false;checked.value=value?state.value.items.map(i=>i.id):[]
}
const labels={uploaded:'В очереди',processing:'Распознаётся',review:'На проверке',failed:'Ошибка обработки',verified:'Проверен',committed:'Обработан',cancelled:'Отменён'}
const statuses={matched:'Совпадение кода',local:'Локальная',missing:'Код не найден',ambiguous:'Несколько совпадений',invalid:'Проверить строку',legacy:'Перенесено',manual:'Вручную',excluded:'Исключено',deferred:'Отложено'}
const job=computed(()=>state.value?.sources.find(j=>j.id===source.value))
const pending=computed(()=>['uploaded','processing'].includes(job.value?.status))
const ready=computed(()=>['review','verified','committed'].includes(job.value?.status))
const current=computed(()=>state.value?.sources.find(j=>j.id===state.value?.source))
const excluded=computed(()=>Object.entries(state.value?.counts||{}).reduce((n,[k,v])=>n+(['missing','invalid','ambiguous','excluded','deferred'].includes(k)?v:0),0))
let serial=0, timer
async function load(start=0){
  clearTimeout(timer)
  const ticket=++serial
  if(!props.active||['cards','departments'].includes(props.view))return
  loading.value=true
  error.value=''
  checked.value=[];all.value=false;decision.value='';decisionNote.value='';batchRecord.value=null
  offset.value=start
  try{
    const params=new URLSearchParams({view:props.view,version:version.value,source:source.value,q:q.value,offset:start,kind:kind.value,group:filterGroup.value,category:filterCategory.value,diff:diff.value,diffOffset:diffOffset.value})
    const data=await apiRequest(path+'?'+params)
    if(ticket!==serial)return
    if(start&&start>=data.count)return load(Math.max(0,Math.floor((data.count-1)/50)*50))
    applied.value=Object.fromEntries(params)
    state.value=data
    const before=[version.value,source.value].join()
    if(!data.versions.some(v=>v.id===version.value))version.value=data.versions.find(v=>v.id===data.version)?.id||data.versions[0]?.id||''
    if(!data.sources.some(j=>j.id===source.value))source.value=data.source||data.sources[0]?.id||''
    if(before!==[version.value,source.value].join()&&['prices','nsi'].includes(props.view))return load()
    if(pending.value&&['prices','compare'].includes(props.view))timer=setTimeout(()=>load(start),4000)
  }catch(e){if(ticket===serial){error.value=e.message;state.value=null}}
  finally{if(ticket===serial)loading.value=false}
}
watch(()=>[props.view,props.active],()=>{
  diff.value='';diffOffset.value=0;editing.value=null;filterCategory.value='';target.value='';file.value=null;q.value='';kind.value='';filterGroup.value='';notice.value=''
  load()
},{immediate:true})
onBeforeUnmount(()=>{serial++;clearTimeout(timer)})
async function run(fn){
  if(busy.value)return
  busy.value=true;error.value='';notice.value=''
  try{const start=await fn();await load(start??0)}catch(e){error.value=e.message}finally{busy.value=false}
}
function selectVersion(id){
  version.value=id
  q.value=''
  load()
}
function importNsi(body){
  run(async()=>{
    const result=await apiRequest('/cms/nsi/import/',{method:'POST',body})
    version.value=result.id
    q.value=''
    notice.value=result.created?'Редакция '+result.version+' загружена и доступна для сравнения.':'Эта редакция уже загружена. Открыты сохранённые записи.'
  })
}
function upload(){
  const body=new FormData()
  body.append('file',file.value)
  run(async()=>{
    const result=await apiRequest('/cms/price-workspace/imports/',{method:'POST',body})
    source.value=result.id
    q.value='';kind.value=''
    notice.value='Файл принят. После обработки проверьте строки перед сравнением.'
  })
}
async function apply(action){
  const payload={action,edition:state.value.edition,revision:state.value.revision,source:source.value,
    version:version.value,source_revision:job.value?.revision,structure:structure.value,ids:[...checked.value],
    target:target.value,all:all.value,filters:applied.value,count:state.value.count,old:old.value,confirmed:['publish','distribute_missing','distribute_all'].includes(action)}
  const prompts={
    assign:all.value?'Переместить все найденные услуги ('+selection.value+') в выбранную группу черновика?':'',
    distribute_missing:'Распределить по прейскуранту все услуги без группы во всём черновике? Назначенные группы сохранятся.',
    distribute_all:'Заново распределить весь черновик по прейскуранту? Это заменит ручные назначения для строк с распознанным разделом. Услуги без раздела и самостоятельные услуги останутся на месте.',
    compare:'Сформировать черновик? Самостоятельные услуги сохранятся. Решения без однозначной связи с новой строкой останутся в истории. '+(structure.value==='auto'?'Категории и группы будут сформированы заново по прейскуранту. ':structure.value==='empty'?'Категории и группы нужно будет создать заново. ':structure.value==='tree'?'Потребуется заново распределить услуги. ':'Группы будут перенесены для совпадающих услуг. ')+'Предыдущий черновик останется в истории.',
    restore:'Вернуть выбранный черновик для редактирования? Публикация останется прежней.',
    publish:'Опубликовать услуг: '+state.value.included+'? Вне списка останутся: '+excluded.value+'. Проверьте стоимость и распознанные строки. Все блоки сайта с этим справочником обновятся.'
  }
  if(prompts[action]&&!await ask(prompts[action]))return
  run(async()=>{
    const result=await apiRequest(path,{method:'POST',body:JSON.stringify(payload)})
    notice.value={compare:'Сформирован черновик. Проверьте результат и распределите услуги.',assign:'Группа сохранена в черновике.',restore:'Черновик восстановлен.',publish:'Справочник опубликован. Состав страниц и меню сохранён.'}[action]
    if(result.archived)notice.value+=' Решений только в предыдущем черновике — '+result.archived+'. Проверьте историю перед публикацией.'
    if(action.startsWith('distribute_')){
      notice.value='Изменено назначений — '+result.assigned+'. Осталось без группы — '+result.remaining+'.'
      target.value='';editing.value=null
      if(result.remaining)notice.value+=' Проверьте услуги без раздела вручную.'
    }
    diff.value='';diffOffset.value=0
    if(action==='restore'){source.value='';version.value='';old.value=''}
    if(action!=='assign'){kind.value='';filterGroup.value='';filterCategory.value='';q.value=''}
    else if(!filterGroup.value&&!kind.value&&!q.value)return offset.value
  })
}
</script>
<template>
<section class="directory" :aria-busy="loading||busy">
  <p v-if="error" role="alert">{{error}} <button v-if="state" @click="load()">Обновить список</button></p><p v-if="notice" role="status">{{notice}}</p>
  <CatalogEntryDialog v-if="editor&&state" :editor="editor" :state="state" @close="editor=null" @saved="savedEntry"/>
  <button v-if="!state" :disabled="loading" @click="load()">Обновить</button>
  <fieldset v-else :disabled="busy||loading">
    <NsiDirectoryEditor v-if="view==='nsi'" :versions="state.versions" :selected="version" :admin="admin"
      @select="selectVersion" @upload="importNsi" @next="emit('view','prices')" />
    <template v-if="view==='prices'">
      <h2>Прейскурант</h2>
      <p>Excel обрабатывается при загрузке. Для PDF дождитесь распознавания и проверьте результат.</p>
      <form @submit.prevent="upload">
        <label>Файл до 20 МиБ<input required type="file" accept=".xlsx,.pdf" @change="file=$event.target.files[0]"></label>
        <button class="editor-button editor-button--primary" :disabled="!file">Загрузить прейскурант</button>
        <button type="button" :disabled="!source" @click="emit('prices',source)">Проверить и исправить строки</button>
      </form>
    </template>
    <template v-if="view==='compare'">
      <h2>Формирование справочника сайта</h2>
      <p>Сравнение по коду. При совпадении код и название берутся из НСИ, стоимость — из прейскуранта. Для локальных услуг название и стоимость берутся из прейскуранта. Их можно изменить в черновике. Повторные тарифы сохраняются отдельно.</p>
    </template>
    <div v-if="['prices','compare'].includes(view)" class="line">
      <label v-if="view==='compare'">Редакция НСИ<select v-model="version" @change="load()"><option v-for="v in state.versions" :key="v.id" :value="v.id">{{v.version}}</option></select></label>
      <label v-if="view!=='nsi'">История загрузок прейскуранта<select v-model="source" @change="load()"><option v-for="s in state.sources" :key="s.id" :value="s.id">{{s.name}} · {{new Date(s.date).toLocaleString('ru')}}</option></select></label>
    </div>
    <div v-if="view==='prices'&&job" class="line">
      <strong>{{labels[job.status]}}</strong>
      <button @click="browse()">Все строки · {{job.total}}</button>
      <button :aria-pressed="kind==='missing'" @click="browse('','','missing')">Без цены · {{job.missing}}</button>
      <button :aria-pressed="kind==='local'" @click="browse('','','local')">Без кода</button>
      <button :aria-pressed="kind==='errors'" @click="browse('','','errors')">Ошибки распознавания</button>
      <a :href="'/api/cms/price-workspace/imports/'+source+'/source/'">Скачать оригинал</a>
      <button :disabled="!ready" @click="emit('view','compare')">К сравнению →</button>
    </div>
    <p v-if="view==='compare'&&!source">Загрузите файл во вкладке «Прейскурант».</p>
    <p v-if="!version&&view==='compare'">Сначала загрузите редакцию НСИ.</p>
    <p v-if="['prices','compare'].includes(view)&&job?.pages">Страниц PDF · {{job.pages}}. Без распознанных строк · {{job.empty_pages}}. Проверьте полноту, коды и суммы по оригиналу.</p>
    <p v-if="view!=='nsi'&&pending">Идёт обработка PDF. Список обновится автоматически.</p>
    <p v-if="view!=='nsi'&&job?.status==='failed'">Файл не обработан. Откройте проверку строк во вкладке «Прейскурант».</p>
    <template v-if="view==='compare'">
      <label>Распределение услуг<select v-model="structure">
        <option value="auto">Автоматически по прейскуранту</option>
        <option value="empty">Вручную с пустой структурой</option>
        <option value="tree" :disabled="!tree.length">Скопировать только категории и группы</option>
        <option value="reuse" :disabled="!tree.length">Скопировать структуру и распределение совпадающих услуг</option>
      </select></label>
      <p v-if="structure==='auto'">Первый уровень станет категорией, остальные — названием группы. Если указана только категория, создаётся группа «Общие услуги». Проверьте распознанные названия в справочнике. Там можно переименовать разделы и добавить свои. Услуги без раздела останутся без группы.</p>
      <p>Самостоятельные услуги сохраняются. Решения по прейскуранту переносятся при однозначном совпадении. Остальные доступны в истории. При копировании распределения учитываются исходный код и название.</p>
      <div class="line"><button class="editor-button editor-button--primary" :disabled="!ready||!version" @click="apply('compare')">Сравнить и сформировать черновик</button>
      <button @click="emit('view','groups')">Распределить по группам</button></div>
      <details v-if="state.history.length"><summary>Предыдущие черновики</summary>
        <select v-model="old"><option value="">Выберите черновик</option><option v-for="h in state.history" :key="h.id" :value="h.id">{{h.name}} · {{h.version}} · {{new Date(h.created).toLocaleString('ru')}}</option></select>
        <button :disabled="!old" @click="apply('restore')">Вернуть черновик</button>
      </details>
      <h3>Результат последнего формирования</h3>
      <p v-if="state.edition&&(state.source!==source||state.version!==version)" class="warn">Ниже показан сохранённый черновик. Для выбранных источников запустите сравнение.</p>
      <p>{{current?current.name+' · НСИ '+state.versions.find(v=>v.id===state.version)?.version:state.edition?'Черновик без сравнения':'Сравнение ещё не выполнено'}} · В справочнике {{state.included}} · Вне списка {{excluded}}</p>
      <p v-if="excluded" class="warn">Выберите статус и отметьте строки для общего решения. Чтобы исправить данные или назначить другой код НСИ, откройте нужную строку.</p>
      <div class="line"><button v-for="(n,k) in state.counts" :key="k" :aria-pressed="kind===k" @click="kind=kind===k?'':k;load()">{{statuses[k]}} · {{n}}</button></div>
    </template>
    <template v-if="view==='groups'&&state.changes">
      <div class="line publication-heading">
        <h2>Справочник услуг сайта</h2>
        <button type="button" class="editor-button" aria-haspopup="dialog"
          :disabled="!state.live" @click="previewPublication">Посмотреть опубликованный справочник</button>
      </div>
      <Teleport to="body">
        <dialog ref="publishedDialog" class="publication-dialog" aria-label="Опубликованный справочник услуг"
          @close="previewOpen=false">
          <header>
            <strong>Опубликованный справочник услуг</strong>
            <button type="button" class="editor-button" autofocus @click="publishedDialog.close()">Закрыть</button>
          </header>
          <div v-if="previewOpen" class="publication-content">
            <Suspense>
              <PublishedServiceList block-id="cms-published-directory" :settings="{catalogSelection:'all',searchable:true}" />
              <template #fallback><p role="status">Загрузка услуг…</p></template>
            </Suspense>
          </div>
        </dialog>
      </Teleport>
      <div class="line">
        <button class="editor-button editor-button--primary" @click="openEntry('new')">Добавить услугу вручную</button>
        <button :disabled="!state.versions.length" @click="openEntry('nsi')">Добавить из НСИ</button>
        <button :disabled="!state.sources.length" @click="openEntry('price')">Добавить из прейскуранта</button>
        <button :aria-pressed="kind==='edited'" @click="browse('','',kind==='edited'?'':'edited')">Ручные изменения</button>
        <button v-if="excluded" @click="emit('view','compare')">Разобрать строки вне списка ({{excluded}})</button>
      </div>
      <p v-if="state.price_changed" class="warn">Прейскурант изменён после формирования. Повторите сравнение перед публикацией.</p>
      <div class="metrics">
        <div>Опубликовано<strong>{{state.changes.total}}</strong></div>
        <div>В черновике<strong>{{state.included}}</strong></div>
        <div>Без группы<strong>{{state.unassigned}}</strong></div>
        <div>Вне справочника<strong>{{excluded}}</strong></div>
      </div>
      <section v-if="state.source" class="review">
        <h3>Распределение по прейскуранту</h3>
        <p>{{current?.name}} · Действие применяется ко всему черновику независимо от фильтров. Недостающие категории и группы создаются автоматически.</p>
        <div class="line">
          <button class="editor-button editor-button--primary" :disabled="!state.unassigned||state.price_changed" @click="apply('distribute_missing')">Распределить услуги без группы ({{state.unassigned}})</button>
          <button class="editor-button" :disabled="!state.included||state.price_changed" @click="apply('distribute_all')">Распределить заново</button>
        </div>
      </section>
      <details class="review">
        <summary>Сравнить с публикацией и опубликовать</summary>
        <p>Совпадают {{state.changes.unchanged}} · Добавятся {{state.changes.added}} · Уйдут {{state.changes.removed}}</p>
        <p>Изменение названия, кода, цены или группы учитывается как удаление прежней строки и добавление новой.</p>
        <div class="line">
          <button :disabled="!state.changes.added" :aria-pressed="diff==='added'" @click="showChanges('added')">Что добавится</button>
          <button :disabled="!state.changes.removed" :aria-pressed="diff==='removed'" @click="showChanges('removed')">Что уйдёт</button>
        </div>
        <div v-if="diff&&state.changes.items.length" class="scroll">
          <table><thead><tr><th>Код</th><th>Услуга</th><th>Группа</th><th>Цена, ₽</th></tr></thead>
          <tbody><tr v-for="(row,i) in state.changes.items" :key="i"><td>{{row.code||'—'}}</td><td>{{row.title}}</td><td>{{row.category||'Без категории'}} / {{row.group||'Без группы'}}</td><td>{{row.price??'—'}}</td></tr></tbody></table>
          <div class="line"><button :disabled="!diffOffset" @click="showChanges(diff,diffOffset-20)">Назад</button>
          {{diffOffset+1}}–{{diffOffset+state.changes.items.length}} из {{state.changes[diff]}}
          <button :disabled="diffOffset+20>=state.changes[diff]" @click="showChanges(diff,diffOffset+20)">Далее</button></div>
        </div>
        <p v-if="state.unassigned">Сначала распределите оставшиеся услуги по группам.</p>
        <button class="editor-button editor-button--primary" :disabled="!state.included||!!state.unassigned||state.price_changed" @click="apply('publish')">Опубликовать справочник</button>
      </details>
      <button v-if="!state.edition" @click="emit('view','compare')">Сформировать черновик</button>
    </template>
    <div :class="{columns:view==='groups'}">
      <aside v-if="view==='groups'">
        <h3>Категории и группы</h3>
        <button :aria-pressed="!filterCategory&&!filterGroup&&!kind" @click="browse()">Все услуги · {{state.included}}</button>
        <button :aria-pressed="kind==='unassigned'" @click="browse('','','unassigned')">Без группы · {{state.unassigned}}</button>
        <div class="line"><button @click="editNode('category')">Добавить категорию</button><button :disabled="!tree.length" @click="editNode('group',null,filterCategory)">Добавить группу</button></div>
        <form v-if="editing" class="node" @submit.prevent="saveNode">
          <label>{{editing.node==='group'?'Название группы':'Название категории'}}<input required maxlength="300" v-model="editing.name"></label>
          <label v-if="editing.node==='group'">Категория<select v-model="editing.parent" required><option v-for="c in tree" :key="c.id" :value="c.id">{{c.title}}</option></select></label>
          <button class="editor-button editor-button--primary">{{editing.key?'Сохранить':'Создать'}}</button>
          <button type="button" @click="editing=null">Отмена</button>
        </form>
        <div class="branches">
          <details v-for="c in tree" :key="c.id">
            <summary>{{c.title}} · {{c.count}}</summary>
            <div class="branch"><button :aria-pressed="filterCategory===c.id" @click="browse(c.id)">Вся категория</button><button :aria-label="'Изменить категорию '+c.title" title="Переименовать категорию" @click="editNode('category',c)">✎</button></div>
            <div class="branch" v-for="g in c.groups" :key="g.id">
              <button :aria-pressed="filterGroup===g.id" @click="browse('',g.id)">{{g.title}} · {{g.count}}</button>
              <button :aria-label="'Изменить группу '+g.title" title="Переименовать или перенести группу" @click="editNode('group',g,c.id)">✎</button>
            </div>
            <button @click="editNode('group',null,c.id)">+ Добавить группу</button>
          </details>
        </div>
      </aside>
      <div class="results">
      <template v-if="view==='groups'&&state.edition">
        <div class="line">
          <label>Переместить в группу<select v-model="target"><option value="">Выберите группу</option>
            <optgroup v-for="c in tree" :key="c.id" :label="c.title"><option v-for="g in c.groups" :key="g.id" :value="g.id">{{g.title}}</option></optgroup>
          </select></label>
          <button class="editor-button editor-button--primary" :disabled="!selection||!target||q!==applied.q" @click="apply('assign')">Переместить ({{selection}})</button>
        </div>
      </template>
      <template v-if="catalogView&&state.edition">
        <div class="line"><button v-if="state.count" :disabled="q!==applied.q" :aria-pressed="all" @click="selectPage(true);all=true">Выбрать все результаты ({{state.count}})</button>
          <button v-if="selection" @click="selectPage(false)">Снять выделение</button></div>
        <section v-if="selection" class="decision">
          <div class="line">
            <label>Выбрано строк · {{selection}}<select v-model="decision">
              <option value="">Выберите действие</option>
              <option v-if="view==='compare'" value="local">Добавить как локальные</option>
              <option v-if="view==='compare'" value="link">Сопоставить с одной записью НСИ</option>
              <option value="deferred">Отложить</option>
              <option value="excluded">Исключить из справочника</option>
            </select></label>
            <label v-if="decision">Комментарий<input v-model="decisionNote" maxlength="500"></label>
          </div>
          <NsiServicePicker v-if="decision==='link'" v-model="batchRecord" :pinned="state.version"/>
          <p v-if="decision==='local'">Исходный код останется в прейскуранте. На сайте нормативный код не показывается.</p>
          <p v-if="decision==='excluded'||decision==='deferred'">Услуги уйдут из групп. Вернуть их можно в разделе формирования.</p>
          <button v-if="decision" class="editor-button editor-button--primary" :disabled="q!==applied.q||(decision==='link'&&!batchRecord)" @click="resolveSelection">Применить к выбранным</button>
        </section>
      </template>
    <form @submit.prevent="load()"><input v-model="q" @input="selectPage(false)" type="search" maxlength="200" placeholder="Поиск по коду или названию"><button>Найти</button><button type="button" @click="q='';browse()">Сбросить</button></form>
    <div class="line"><span>Найдено {{state.count}}</span><button :disabled="!offset" @click="load(offset-50)">Назад</button><span>{{offset/50+1}} / {{Math.max(1,Math.ceil(state.count/50))}}</span><button :disabled="offset+50>=state.count" @click="load(offset+50)">Далее</button></div>
    <div class="scroll"><table>
      <thead><tr><th v-if="catalogView"><input type="checkbox" aria-label="Выбрать страницу" :checked="checked.length>0&&checked.length===state.items.length" @change="selectPage($event.target.checked)"></th><th>Код услуги</th><th>Наименование услуги</th><th v-if="view!=='nsi'">Цена, ₽</th><th v-if="view==='compare'">Результат</th><th v-if="view==='groups'">Категория / группа</th><th>Действия</th></tr></thead>
      <tbody><tr v-for="i in state.items" :key="i.id">
        <td v-if="catalogView"><input type="checkbox" v-model="checked" :disabled="all" :value="i.id" :aria-label="i.title"></td>
        <td>{{i.code||'—'}}<small v-if="i.source_code&&i.source_code!==i.code">Исходный код {{i.source_code}}</small></td><td>{{i.title}}
          <small v-if="i.manual">Ручное решение · {{i.note||'сохранено'}}</small>
          <small v-if="i.price_differs" class="warn">Цена в прейскуранте · {{i.original_price??'не указана'}}. Проверьте ручную цену.</small>
          <small v-if="i.flags?.length">{{i.flags.join(' · ')}}</small><small v-if="i.active===false">Недействующая запись</small><small v-if="i.excluded">Исключена</small>
        <small v-if="view==='compare'&&i.original_title&&i.original_title!==i.title">В прейскуранте · {{i.original_title}}</small><small v-if="i.heading">Прейскурант · {{i.heading}}</small><small v-if="i.page||i.line">{{i.page?'Страница '+i.page+' ':''}}{{i.line?'Строка '+i.line:''}}</small></td>
        <td v-if="view!=='nsi'">{{i.price??'—'}}</td><td v-if="view==='compare'">{{statuses[i.kind]}}</td>
        <td v-if="view==='groups'">{{i.group?i.category+' / '+i.group:'Без группы'}}</td>
        <td>
          <button v-if="catalogView" @click="openEntry('edit',i)">{{view==='compare'?'Разобрать':'Изменить'}}</button>
          <button v-else-if="view==='nsi'" :disabled="!i.active||!i.code" @click="openEntry('nsi',{title:i.title,record:{...i,name:i.title}})">Добавить</button>
          <div class="line" v-else>
            <button v-if="job?.status==='review'||job?.status==='verified'" @click="openEntry('source',i)">Исправить</button>
            <button v-if="!i.in_catalog&&!i.excluded" @click="openEntry('price',i)">Добавить</button>
            <small v-if="i.in_catalog">Есть в результатах формирования</small>
          </div>
        </td>
      </tr></tbody>
    </table></div>
    <button v-if="offset+50<state.count" @click="load(offset+50)">Следующие 50</button>
      </div>
    </div>
  </fieldset>
</section>
</template>
<style scoped>
.publication-heading{justify-content:space-between}
.publication-dialog{width:min(1200px,94vw);max-width:94vw;max-height:90dvh;padding:0;border:0;border-radius:14px;background:white;color:var(--brand-graphite);margin:auto}
.publication-dialog[open]{display:flex;flex-direction:column}
.publication-dialog::backdrop{background:rgb(24 34 48 / 55%)}
.publication-dialog header{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px 20px;border-bottom:1px solid var(--brand-gray)}
.publication-dialog header button{flex:none}
.publication-content{overflow:auto;overscroll-behavior:contain;padding:clamp(12px,2vw,28px)}
.decision{display:grid;gap:12px;padding:14px;background:var(--editor-canvas);border-radius:var(--editor-radius-md)}
.directory{padding:20px 24px;min-width:0}
fieldset{display:grid;gap:16px;border:0;padding:0;margin:0;min-width:0;grid-template-columns:minmax(0,1fr)}
h2,h3,p{margin:0}p,small{line-height:1.55}small{display:block;color:var(--editor-ink-soft)}
.line,form,.inline{display:flex;flex-wrap:wrap;gap:10px;align-items:center}form{align-items:end}
label{display:grid;gap:5px;font-size:14px;max-width:100%}button{justify-self:start}
.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:left;padding:12px 9px;border-bottom:1px solid var(--editor-border,#ddd);vertical-align:top;overflow-wrap:anywhere}
th{background:var(--editor-canvas)}input[type=checkbox]{width:17px;height:17px}td:nth-last-child(2){min-width:80px}
[role=alert]{color:var(--editor-danger)}summary{cursor:pointer}
.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:10px}
.metrics div,.review,.node{background:var(--editor-canvas);padding:14px;border-radius:var(--editor-radius-md)}
.metrics strong{display:block;font-size:24px;color:var(--editor-ink);margin-top:6px}
.review p{margin:10px 0}.warn{color:#854900}
.columns{display:grid;grid-template-columns:minmax(230px,29%) minmax(0,1fr);gap:20px;align-items:start}
.results,aside{display:grid;min-width:0;gap:12px;grid-template-columns:minmax(0,1fr)}
aside{border-right:1px solid var(--editor-border);padding-right:14px}
.branches{max-height:65vh;overflow:auto}
summary{font-weight:600;line-height:1.45;padding:10px 0;overflow-wrap:anywhere}
.branch{display:grid;grid-template-columns:1fr auto;gap:4px;margin-bottom:4px}
.branch button{text-align:left;overflow-wrap:anywhere;width:100%;font-size:13px}
.node label,.node input,.node select{width:100%;box-sizing:border-box}
@media(max-width:980px){.columns{grid-template-columns:minmax(0,1fr)}aside{border:none}.branches{max-height:36vh}}
</style>
