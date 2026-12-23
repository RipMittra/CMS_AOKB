<script setup>
import { useNotificationSource } from "~/composables/useNotifications.js"
import { ref, onMounted, watch } from 'vue'
import { apiRequest } from '../../../../api/index.js'
import { useNsiSearch } from './useNsiSearch.js'
import NsiServicePicker from './NsiServicePicker.vue'
const props = defineProps({ canManage: Boolean })
const emit = defineEmits(['busy'])
const { q,status,items,total,offset,nextOffset,loading,error,load,pageSize } = useNsiSearch({initialStatus:'all'})
const dictionary = ref(null), versions = ref([]), versionNext = ref(null)
const busy = ref(false), failure = ref(''), message = ref('')
useNotificationSource(message, "info")
const showImport = ref(false), showHistory = ref(false), file = ref(null), number = ref('')
const comparison = ref(null), selectedVersion = ref(null), confirmed = ref(false), remote = ref(null)
const showMatches = ref(false), matches = ref([]), matchNext = ref(null), selectedMatch = ref(null)
const candidate = ref(null), reason = ref(''), detail = ref(null)
watch([q,status,offset],()=>{detail.value=null})
const prefix = '/cms/nsi/'
const oid = '1.2.643.5.1.13.13.11.1070'
async function refresh() {
  detail.value=null
  dictionary.value = (await apiRequest(prefix+'dictionaries/')).items[0]
  await load(0)
}
async function run(fn) {
  if(busy.value) return
  busy.value=true;emit('busy',true);failure.value='';message.value=''
  try { await fn() } catch(e) { failure.value=e.message }
  finally { busy.value=false;emit('busy',false) }
}
onMounted(() => run(refresh))
function selectFile(e) {
  file.value=e.target.files?.[0] || null
  const match=file.value?.name.match(/^\d+(?:\.\d+)+_(\d+(?:\.\d+)*)(?:_csv)?\.(?:zip|csv)$/i)
  if(match) number.value=match[1]
}
async function inspect(v) {
  selectedVersion.value=v;confirmed.value=false;comparison.value=null
  comparison.value=await apiRequest(prefix+`versions/${v.id}/comparison/`)
}
function upload() { return run(async()=>{
  const body=new FormData()
  body.append('file',file.value);body.append('oid',oid);body.append('version',number.value.trim())
  const v=await apiRequest(prefix+'import/',{method:'POST',body})
  showImport.value=false;file.value=null
  await refresh();if(showHistory.value)await fetchVersions()
  if(v.status==='staged') await inspect(v)
  message.value=`Прочитано записей: ${v.total}. ${v.created?'Версия загружена на проверку.':'Версия уже была импортирована.'}`
})}
async function fetchVersions(at=0) {
  if(!dictionary.value?.id) { versions.value=[];versionNext.value=null;return }
  const result=await apiRequest(prefix+`dictionaries/${dictionary.value.id}/versions/?offset=${at}`)
  versions.value=at?[...versions.value,...result.items]:result.items;versionNext.value=result.next_offset
}
function history() {showHistory.value=!showHistory.value;if(showHistory.value)run(()=>fetchVersions())}
function checkRemote(){return run(async()=>{remote.value=null;remote.value=await apiRequest(prefix+'check-update/',{method:'POST'})})}
function download(){return run(async()=>{
  const v=await apiRequest(prefix+'download/',{method:'POST',body:JSON.stringify({version:remote.value.version})})
  remote.value=null;await refresh();if(showHistory.value)await fetchVersions();if(v.status==='staged')await inspect(v)
})}
function activate(){return run(async()=>{
  await apiRequest(prefix+`versions/${selectedVersion.value.id}/activate/`,{method:'POST',body:JSON.stringify({
    confirmed:confirmed.value,expected_active_version_id:comparison.value.active_version_id
  })})
  selectedVersion.value=null;comparison.value=null;confirmed.value=false;showMatches.value=false;selectedMatch.value=null
  await refresh();if(showHistory.value)await fetchVersions()
  message.value='Справочник активирован. Цены и публикации не изменены.'
})}
async function fetchMatches(at=0) {
  const id=dictionary.value?.active_version?.id;if(!id)return
  const data=await apiRequest(prefix+`versions/${id}/matches/?offset=${at}`)
  matches.value=at?[...matches.value,...data.items]:data.items;matchNext.value=data.next_offset
}
function openMatches(){showMatches.value=!showMatches.value;selectedMatch.value=null;if(showMatches.value)run(()=>fetchMatches())}
function chooseMatch(m){selectedMatch.value=m;candidate.value=m.candidate?.selectable?m.candidate:null;reason.value=''}
function review(action){return run(async()=>{
  await apiRequest(prefix+`matches/${selectedMatch.value.id}/review/`,{method:'POST',body:JSON.stringify({
    action,candidate_id:candidate.value?.id??null,reason:reason.value
  })})
  selectedMatch.value=null;await fetchMatches()
})}
</script>
<template>
  <section class="nsi-directory">
    <header><div><h1>НСИ</h1><p>Номенклатура медицинских услуг</p><p class="nsi-context">Загрузка справочника не добавляет услуги на сайт и не публикует цены.</p></div></header>
    <p v-if="failure" role="alert" class="error cms-context-error">{{ failure }}</p>
    
    <p v-if="busy" role="status">Выполняется операция…</p>
    <div class="panel">
      <div class="toolbar">
        <strong v-if="dictionary?.active_version">Версия {{ dictionary.active_version.version }} · {{ dictionary.selectable }} доступно для выбора</strong>
        <strong v-else>Справочник не активирован</strong>
        <div class="actions">
          <button v-if="canManage" :disabled="busy" @click="showImport=!showImport"><UIcon name="i-tabler-upload" aria-hidden="true" /> Импорт CSV</button>
          <button v-if="canManage" :disabled="busy" @click="checkRemote"><UIcon name="i-tabler-refresh" aria-hidden="true" /> Проверить обновления</button>
          <button :disabled="busy" @click="history"><UIcon name="i-tabler-history" aria-hidden="true" /> История</button>
          <button v-if="canManage && dictionary?.active_version" :disabled="busy" @click="openMatches"><UIcon name="i-tabler-checklist" aria-hidden="true" /> Проверка соответствий</button>
        </div>
      </div>
      <form v-if="showImport && canManage" class="subpanel" @submit.prevent="upload">
        <h2>Импорт справочника</h2>
        <label>CSV или ZIP с CSV (до 10 МиБ)<input type="file" accept=".csv,.zip" :disabled="busy" required @change="selectFile"></label>
        <label>Версия<input v-model="number" placeholder="2.10" maxlength="64" required :disabled="busy"></label>
        <p>OID: {{ oid }}</p>
        <button type="submit" :disabled="busy || !file || !number.trim()">Загрузить на проверку</button>
      </form>
      <div v-if="remote" class="subpanel">
        <p>Версия федерального справочника: {{ remote.version }}. {{ remote.already_imported?'Уже загружена.':'Не загружена.' }}</p>
        <button v-if="remote.newer && !remote.already_imported" :disabled="busy" @click="download">Скачать CSV</button>
      </div>
      <div v-if="showHistory" class="subpanel">
        <h2>История версий</h2>
        <p v-if="!versions.length">Версий пока нет.</p>
        <div v-for="v in versions" :key="v.id" class="toolbar">
          <span>{{ v.version }} · {{ v.id===dictionary?.active_version?.id?'Действует':v.status==='staged'?'На проверке':'Историческая' }}</span>
          <button v-if="canManage && v.status==='staged'" :disabled="busy" @click="run(()=>inspect(v))">Проверить</button>
        </div>
        <button v-if="versionNext!==null" :disabled="busy" @click="run(()=>fetchVersions(versionNext))">Ещё</button>
      </div>
      <div v-if="comparison && canManage" class="subpanel">
        <h2>Проверка версии {{ selectedVersion.version }}</h2>
        <p>Совпадений: {{ comparison.counts.exact }} · Изменено: {{ comparison.counts.review }} · Отсутствует: {{ comparison.counts.missing }} · Новых ID: {{ comparison.counts.new }}</p>
        <p>Связи с изменившимися записями текущей версии: услуги {{ comparison.affected_current_version.services }}, цены {{ comparison.affected_current_version.prices }}, публикации {{ comparison.affected_current_version.publications }}.</p>
        <p>Изменившиеся и неоднозначные связи не будут автоматически перенесены. После активации их можно проверить отдельно.</p>
        <label class="inline"><input type="checkbox" v-model="confirmed" :disabled="busy"> Проверил источник, номер версии и результаты сравнения</label>
        <button :disabled="busy || !confirmed" @click="activate">Активировать версию</button>
        <button :disabled="busy" @click="comparison=null;selectedVersion=null">Закрыть</button>
      </div>
      <div v-if="showMatches && canManage" class="subpanel">
        <h2>Соответствия, требующие проверки</h2>
        <p v-if="!matches.length">Нет записей на проверке.</p>
        <div v-for="m in matches" :key="m.id" class="toolbar">
          <span>{{ m.old.code }} · {{ m.old.name }}<br><small>{{ m.reason }}</small></span>
          <button :disabled="busy" @click="chooseMatch(m)">Проверить</button>
        </div>
        <button v-if="matchNext!==null" :disabled="busy" @click="run(()=>fetchMatches(matchNext))">Ещё</button>
        <div v-if="selectedMatch" class="subpanel">
          <strong>Исходная запись: {{ selectedMatch.old.name }}</strong>
          <NsiServicePicker v-model="candidate" :disabled="busy" />
          <label>Основание решения<textarea v-model="reason" maxlength="2000" rows="2"></textarea></label>
          <div class="actions">
            <button :disabled="busy || !candidate || !reason.trim()" @click="review('approve')">Подтвердить соответствие</button>
            <button :disabled="busy || !reason.trim()" @click="review('reject')">Отклонить</button>
            <button :disabled="busy" @click="selectedMatch=null">Закрыть</button>
          </div>
        </div>
      </div>
      <div class="toolbar">
        <input v-model="q" maxlength="200" placeholder="Поиск по названию, коду или ID" aria-label="Поиск НСИ">
        <select v-model="status" aria-label="Актуальность">
          <option value="all">Все записи</option><option value="selectable">Действующие</option><option value="inactive">Недоступные</option>
        </select>
      </div>
      <p v-if="loading" role="status">Загрузка…</p><p v-else-if="error" role="alert" class="cms-context-error">{{ error }}</p>
      <p v-else-if="!items.length">Записи не найдены.</p>
      <div v-else class="table-wrap">
        <table><thead><tr><th>Код услуги</th><th>Наименование</th><th>Актуальность</th></tr></thead>
          <tbody><tr v-for="r in items" :key="r.id">
            <td>{{ r.code || '—' }}</td><td><button class="row-name" type="button" @click="detail=r">{{ r.name }}</button></td>
            <td>{{ r.selectable?'Действует':r.is_active?'Без кода':'Не действует' }}</td>
          </tr></tbody>
        </table>
      </div>
      <div v-if="detail" class="subpanel">
        <div class="toolbar"><strong>{{ detail.name }}</strong><button type="button" @click="detail=null">Закрыть</button></div>
        <p>Федеральный ID: {{ detail.external_id }} · Внутренний ID: {{ detail.id }}</p>
        <p>Код: {{ detail.code || '—' }} · Дата прекращения действия: {{ detail.date_out || '—' }}</p>
      </div>
      <div class="toolbar"><small>Найдено: {{ total }}</small><div class="actions">
        <button :disabled="loading || offset===0" @click="load(Math.max(0,offset-pageSize))">Назад</button>
        <button :disabled="loading || nextOffset===null" @click="load(nextOffset)">Далее</button>
      </div></div>
    </div>
  </section>
</template>
<style scoped>
.nsi-directory{padding:12px 24px 24px;display:grid;gap:12px;color:var(--editor-ink)}
h1{font-size:24px;font-weight:700}h2{font-size:17px;font-weight:600}
.nsi-directory header h1{margin:0 0 2px;font-size:22px;line-height:1.25}.nsi-directory header p{margin:0}.nsi-directory header .nsi-context{margin-top:5px;color:var(--editor-ink-soft);font-size:13px}
.panel,.subpanel{display:grid;gap:12px;padding:16px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-lg);background:var(--editor-surface)}
.toolbar,.actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:space-between}.actions{justify-content:flex-start}
input,select,button,textarea{font:inherit;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);padding:8px;background:var(--editor-surface);color:var(--editor-ink)}button{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:36px}
.toolbar>input{flex:1;min-width:180px}button{cursor:pointer}button:disabled{opacity:.5;cursor:default}
label{display:grid;gap:4px}.inline{display:flex;align-items:center}.table-wrap{overflow:auto}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{text-align:left;padding:10px;border-bottom:1px solid var(--editor-border);vertical-align:top}
.row-name{border:0;padding:0;text-align:left;background:transparent;text-decoration:underline;text-underline-offset:3px}th{background:var(--editor-canvas)}td:first-child,td:last-child{white-space:nowrap}.error{color:var(--editor-danger)}
</style>
