<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useNotificationSource } from "~/composables/useNotifications.js"
import { createUuid } from '../../../../shared/cryptoCompat.js'
import { computed, ref, watch } from 'vue'
import { apiRequest } from '../../../../api/index.js'
import { directoryRecord, localUnitChanges } from '../../../../shared/blocks/medicalDirectory.js'
import DirectorySourceInfo from './DirectorySourceInfo.vue'
const props = defineProps({ block: { type: Object, required: true }, disabled: Boolean })
const record = ref(null), pending = ref(null), busy = ref(false), error = ref(''), notice = ref('')
useTransportErrorSource(error)
useNotificationSource(notice, "info")
const storageBlocked = ref(false)
const endpoint = computed(() => '/cms/medical-' + (props.block.type === 'catalogEntry' ? 'centers/' : 'departments/') + props.block.settings.directoryId + '/')
const storageKey = () => 'aokb-unit-publish-' + (localStorage.getItem('aokb-cms-user') || 'session') + '-' + endpoint.value
const preview = computed(() => record.value ? localUnitChanges(directoryRecord(record.value)) : null)
const contentPreview = computed(() => (preview.value?.content.blocks ?? []).map(b => {
  const data = b.data ?? {}
  return data.descriptionHtml?.replace(/<[^>]*>/g, ' ') || data.description || data.text || data.title || b.name || b.type
}).join('\n\n'))
watch(endpoint, () => {
  record.value = null; pending.value = null; error.value = ''; notice.value = ''; storageBlocked.value = false
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey()) || 'null')
    if (saved !== null && (typeof saved !== 'object' || Object.keys(saved).sort().join(',') !== 'expected_published_revision,expected_revision,operation_id' || typeof saved.operation_id !== 'string' || !/^[0-9a-f-]{36}$/i.test(saved.operation_id) || !Number.isSafeInteger(saved.expected_revision) || saved.expected_revision < 1 || !Number.isSafeInteger(saved.expected_published_revision) || saved.expected_published_revision < 0)) throw new Error('Invalid journal')
    pending.value = saved
  }
  catch { storageBlocked.value = true; error.value = 'Не удалось прочитать незавершённую публикацию. Не начинайте новую операцию до восстановления локального хранения.' }
}, { immediate: true })
async function load() {
  if (storageBlocked.value) return
  const path = endpoint.value
  busy.value = true; error.value = ''; notice.value = ''
  try {
    const result = await apiRequest(path)
    if (endpoint.value !== path) return
    if (result.id !== props.block.settings.directoryId || !Number.isSafeInteger(result.published_revision) || result.published_revision < 0) throw new Error('Некорректный ответ справочника.')
    directoryRecord(result)
    record.value = result
  } catch (e) { if (endpoint.value === path) error.value = e.message }
  finally { busy.value = false }
}
async function publish() {
  if (storageBlocked.value) return
  const path = endpoint.value, key = storageKey()
  busy.value = true; error.value = ''; notice.value = ''
  try {
    let request = pending.value
    if (!request) {
      if (!record.value) throw new Error('Сначала просмотрите сохранённую запись.')
      request = { operation_id: createUuid(), expected_revision: record.value.draft_revision, expected_published_revision: record.value.published_revision }
      // Persist the exact request before sending; a retry must publish the same version.
      localStorage.setItem(key, JSON.stringify(request))
      pending.value = request
    }
    const result = await apiRequest(path + 'publish/', { method: 'POST', body: JSON.stringify(request) })
    if (result.id !== path.split('/').at(-2) || result.published_revision !== request.expected_revision) throw new Error('Не удалось подтвердить результат. Повторите прежний запрос.')
    localStorage.removeItem(key)
    if (endpoint.value !== path) return
    pending.value = null; record.value = null
    notice.value = 'Запись опубликована в общем справочнике. Для показа пациентам обновите и опубликуйте нужную страницу отдельно.'
  } catch (e) {
    if (endpoint.value !== path) return
    error.value = e.message
    if ([400, 404].includes(e.status) || ['revision_conflict', 'center_not_published'].includes(e.code)) {
      localStorage.removeItem(key); pending.value = null; record.value = null
    }
  } finally { busy.value = false }
}
</script>

<template>
  <section class="publication" aria-label="Публикация записи справочника">
    <h3>Публикация в справочнике</h3>
    <p>Публикуются сохранённые общие сведения. Текст страницы и отделения центра публикуются отдельными действиями.</p>
    <button type="button" class="editor-button" :disabled="busy || disabled || !!pending || storageBlocked" @click="load">Просмотреть запись перед публикацией</button>
    <template v-if="record">
      <strong>{{ record.title }}</strong>
      <DirectorySourceInfo :record="record" />
      <p>{{ !record.published_revision ? 'Ещё не опубликовано в справочнике' : record.published_revision === record.draft_revision ? 'Текущие общие сведения опубликованы' : 'Есть неопубликованные общие изменения' }}</p>
      <p>{{ record.summary }}</p><p v-if="record.hours">{{ record.hours }}</p>
      <pre>{{ contentPreview }}</pre>
      <p>Вы утверждаете эту сохранённую общую запись целиком, включая вложенные блоки описания. Несохранённые правки страницы в неё не входят.</p>
      <button v-if="record.published_revision !== record.draft_revision" type="button" class="editor-button editor-button--primary" :disabled="busy || disabled || !!pending" @click="publish">Подтвердить публикацию в справочнике</button>
      <button type="button" class="editor-button" :disabled="busy" @click="record = null">Закрыть просмотр</button>
    </template>
    <template v-if="pending">
      <p>Результат публикации ещё не подтверждён. Повторите прежний запрос, чтобы узнать результат без новой публикации.</p>
      <button type="button" class="editor-button" :disabled="busy || disabled" @click="publish">Повторить запрос публикации</button>
    </template>
    <p v-if="error" role="alert" class="cms-context-error">{{ error }}</p>
  </section>
</template>

<style scoped>
.publication {display:grid;gap:8px;padding:10px;border:1px solid var(--editor-border);border-radius:6px;background:var(--editor-surface)}
h3 {margin:0;font-size:14px}p,pre {margin:0;font-size:13px;overflow-wrap:anywhere}
pre {font-family:inherit;white-space:pre-wrap;max-height:180px;overflow:auto}
[role=alert] {color:var(--editor-danger)}
</style>
