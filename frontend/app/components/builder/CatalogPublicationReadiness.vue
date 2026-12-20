<script setup>
import { computed, inject, ref, nextTick } from 'vue'
import { apiRequest } from '../../api/index.js'
import { writeDocument } from '../../shared/pageDocument.js'
const props = defineProps({ blocks: { type: Array, required: true }, scope: String })
const emit = defineEmits(['open-record'])
const editor = inject('catalogEditor')
const busy = ref(false), error = ref(''), result = ref(null), assessed = ref(''), problemsOnly = ref(true)
const panel = ref(null)
const serialized = computed(() => {
  try { return JSON.stringify(writeDocument(props.blocks)) }
  catch { return null }
})
const hasCatalog = computed(() => {
  const find = rows => rows.some(row => row.type === 'catalog' || find(row.children ?? []))
  return find(props.blocks)
})
const stale = computed(() => result.value && assessed.value !== serialized.value)
const displayed = computed(() => result.value?.records.filter(row => !problemsOnly.value || !result.value.blocking_count || row.blocking) ?? [])
const commonLabels = { none: 'Самостоятельная запись страницы', missing: 'Общая запись не найдена', draft: 'В справочнике пока черновик', new_draft: 'Есть опубликованные сведения и новые черновые изменения', published: 'Общие сведения опубликованы' }
const stateLabels = { local: 'На странице', hidden: 'Скрыто', missing: 'Проверьте связь', unpublished: 'Нужна публикация в справочнике', wrong_parent: 'Проверьте принадлежность отделения', update_required: 'Нужно сравнение и применение', ready: 'Утверждённые сведения применены' }
const actionLabels = { unpublished: 'Открыть запись для публикации', update_required: 'Открыть запись для сравнения', missing: 'Открыть настройки связи', wrong_parent: 'Открыть настройки связи' }
const checkedTime = computed(() => result.value ? new Date(result.value.checked_at).toLocaleString('ru-RU') : '')
async function check() {
  const content = serialized.value, scope = props.scope
  if (!content) { error.value = 'Сначала исправьте некорректные настройки блоков.'; return }
  busy.value = true; error.value = ''
  try {
    const answer = await apiRequest('/cms/medical-directory/readiness/', { method: 'POST', body: JSON.stringify({content: JSON.parse(content)}) })
    if (props.scope !== scope || serialized.value !== content) throw new Error('Наполнение изменилось во время проверки. Проверьте раздел заново.')
    if (!Array.isArray(answer?.records) || answer.records.some(row => !row || typeof row.id !== 'string' || !Object.hasOwn(stateLabels, row.state) || typeof row.blocking !== 'boolean') || !Number.isSafeInteger(answer.blocking_count) || answer.blocking_count !== answer.records.filter(row => row.blocking).length || !Number.isFinite(Date.parse(answer.checked_at))) throw new Error('Не удалось прочитать результат проверки.')
    result.value = answer; assessed.value = content
  } catch (e) { error.value = e.message; result.value = null }
  finally { busy.value = false }
}
async function openRecord(row) {
  if (!editor?.getRecord(row.id)) { error.value = 'Запись уже удалена. Проверьте раздел заново.'; return }
  editor.open(row.id)
  emit('open-record', row.id)
  await nextTick()
  const titleInput = document.getElementById(`record-title-${row.id}`)
  titleInput?.focus({preventScroll:true})
  titleInput?.scrollIntoView({block:'nearest',behavior:'auto'})
}
async function showProblems() {
  if (!panel.value) return
  panel.value.open = true
  problemsOnly.value = true
  await check()
  panel.value.scrollIntoView({block:'start',behavior:'smooth'})
}
defineExpose({showProblems})
</script>

<template>
  <details v-if="hasCatalog" ref="panel" class="readiness">
    <summary>Подготовка раздела к публикации<span v-if="result"> · {{ stale ? 'результат устарел' : result.blocking_count ? `требуют внимания: ${result.blocking_count}` : 'связи проверены' }}</span></summary>
    <div class="readiness-content">
      <p>Проверьте центры и отделения текущей страницы. Проверка учитывает наполнение в редакторе, включая ещё не сохранённые правки.</p>
      <ol>
        <li>Проверьте список и откройте записи, которым требуется внимание.</li>
        <li>В записи отдельно сохраните и опубликуйте нужные общие сведения, затем сравните их с наполнением страницы.</li>
        <li>После применения утверждённых сведений проверьте список заново и используйте «Сохранить и опубликовать» для страницы.</li>
      </ol>
      <p>Самостоятельные записи публикуются вместе со страницей. Проверка ничего не сохраняет и не публикует.</p>
      <button type="button" class="editor-button editor-button--primary" :disabled="busy" @click="check">{{ busy ? 'Проверка…' : result ? 'Проверить заново' : 'Проверить центры и отделения' }}</button>
      <p v-if="error" role="alert">{{ error }}</p>
      <template v-if="result">
        <p v-if="stale" role="status" class="readiness-warning">Наполнение изменилось. Этот результат устарел — проверьте раздел заново.</p>
        <p v-else role="status"><strong>{{ result.blocking_count ? `Требуют внимания: ${result.blocking_count}` : 'В связанных записях препятствий для публикации не найдено' }}</strong></p>
        <p>Проверено: {{ checkedTime }}. Всего записей: {{ result.records.length }}. Справочник может измениться после проверки; при публикации сервер проверит его повторно.</p>
        <p>Это проверка связей и утверждённых сведений. Перед публикацией также проверьте текст, контакты и внешний вид страницы.</p>
        <label v-if="result.blocking_count"><input v-model="problemsOnly" type="checkbox" /> Показывать только требующие внимания</label>
        <p v-if="!result.records.length">Записи пока не добавлены. Добавьте центр в настройках каталога.</p>
        <ul>
          <li v-for="row in displayed" :key="row.id">
            <strong>{{ row.title }}</strong>
            <p>{{ row.kind === 'department' ? `Отделение · ${row.center_title || 'центр не указан'}` : 'Центр' }}</p>
            <p><strong>{{ stateLabels[row.state] }}</strong></p>
            <p v-if="row.state !== 'hidden'">{{ commonLabels[row.common_state] }}</p>
            <p>{{ row.message }}</p>
            <p v-if="row.state === 'ready' && row.common_state === 'new_draft'">Новые черновые изменения справочника не мешают публикации уже утверждённого варианта страницы.</p>
            <button type="button" class="editor-button" @click="openRecord(row)">{{ actionLabels[row.state] || 'Открыть запись' }}</button>
          </li>
        </ul>
      </template>
    </div>
  </details>
</template>

<style scoped>
.readiness {margin:12px 20px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-md);background:var(--editor-surface);color:var(--editor-ink)}
summary {padding:12px 16px;cursor:pointer;font-weight:650}
.readiness-content {display:grid;gap:10px;padding:0 16px 16px;font-size:14px}
p {margin:0;overflow-wrap:anywhere}ol {margin:0;padding-left:24px}
ul {list-style:none;padding:0;margin:0;display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}
li {overflow-wrap:anywhere}ul>li {display:grid;gap:6px;align-content:start;border:1px solid var(--editor-border);border-radius:8px;padding:12px}
.editor-button {justify-self:start;white-space:normal;text-align:left}
[role=alert],.readiness-warning {color:var(--editor-danger)}
summary:focus-visible,input:focus-visible {outline:2px solid var(--editor-accent);outline-offset:3px}
</style>
