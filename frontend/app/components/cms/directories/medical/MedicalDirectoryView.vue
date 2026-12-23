<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { createUuid } from '../../../../shared/cryptoCompat.js'
import { apiRequest } from '../../../../api/index.js'
import DirectoryPublication from './DirectoryPublication.vue'

const centers = ref([]), departments = ref([]), center = ref('')
const record = ref(null), form = ref(null), busy = ref(false), error = ref('')
useTransportErrorSource(error)
const dirty = computed(() => form.value && JSON.stringify(form.value) !== JSON.stringify(fields(record.value)))
defineExpose({ hasUnsaved: () => Boolean(dirty.value || busy.value) })

const centerPath = '/cms/medical-centers/'
const endpoint = row => `/cms/medical-${row.kind === 'center' ? 'centers' : 'departments'}/${row.id}/`
const departmentPath = () => `${centerPath}${center.value}/departments/`
function fields(row) {
  return { title: row.title, summary: row.summary, ...(row.kind === 'department' ? { hours: row.hours } : {}) }
}
function select(row) {
  record.value = row
  form.value = fields(row)
}
async function run(action) {
  busy.value = true
  error.value = ''
  try { await action() }
  catch (failure) { error.value = failure.message }
  finally { busy.value = false }
}
async function openCenter(id) {
  await run(async () => {
    const [row, list] = await Promise.all([apiRequest(centerPath + id + '/'), apiRequest(centerPath + id + '/departments/')])
    center.value = id
    departments.value = list.items
    select(row)
  })
}
function openDepartment(id) {
  return run(async () => select(await apiRequest('/cms/medical-departments/' + id + '/')))
}
function add(kind) {
  select({ kind, title: '', summary: '', hours: '', clientId: createUuid() })
}
function save() {
  const row = record.value
  return run(async () => {
    const changes = { ...form.value, title: form.value.title.trim() }
    const operation_id = createUuid()
    const result = await apiRequest(row.id ? endpoint(row) : row.kind === 'center' ? centerPath : departmentPath(), {
      method: row.id ? 'PATCH' : 'POST',
      body: JSON.stringify(row.id ? { operation_id, expected_revision: row.draft_revision, changes } : {
        operation_id, client_id: row.clientId, content: { schemaVersion: 2, blocks: [] }, ...changes,
      }),
    })
    select(result)
    if (result.kind === 'center') {
      if (center.value !== result.id) departments.value = []
      center.value = result.id
      centers.value = (await apiRequest(centerPath)).items
    } else departments.value = (await apiRequest(departmentPath())).items
  })
}
const publicationBlock = computed(() => record.value?.id ? {
  type: record.value.kind === 'center' ? 'catalogEntry' : 'catalogDetail',
  settings: { directoryId: record.value.id },
} : null)

function load() { return run(async () => { centers.value = (await apiRequest(centerPath)).items }) }
onMounted(load)
</script>

<template>
  <section class="medical-directory-editor">
    <h1>Центры и отделения</h1>
    <p>Добавьте центр или отделение и заполните основные сведения. Подробное содержимое карточки редактируется на странице «Центры» после выбора записи в каталоге.</p>
    <p v-if="error" role="alert" class="cms-context-error">{{ error }} <button type="button" :disabled="busy || dirty" @click="load">Обновить список</button></p>
    <section class="directory-card" aria-labelledby="directory-selection">
    <h2 id="directory-selection">Выбор записи</h2>
    <div class="directory-picker">
    <label>Центр
      <select :value="center" :disabled="busy || dirty" @change="openCenter($event.target.value)">
        <option value="" disabled>Выберите центр</option>
        <option v-for="row in centers" :key="row.id" :value="row.id">{{ row.title }}</option>
      </select>
    </label>
    <button class="editor-button" type="button" :disabled="busy || dirty" @click="add('center')"><UIcon name="i-tabler-plus" aria-hidden="true" /> Добавить центр</button>
    </div>
    <div v-if="center" class="directory-picker">
    <label v-if="center">Отделение
      <select :value="record?.kind === 'department' ? record.id : ''" :disabled="busy || dirty" @change="openDepartment($event.target.value)">
        <option value="" disabled>Выберите отделение</option>
        <option v-for="row in departments" :key="row.id" :value="row.id">{{ row.title }}</option>
      </select>
    </label>
    <button v-if="center" class="editor-button" type="button" :disabled="busy || dirty" @click="add('department')"><UIcon name="i-tabler-plus" aria-hidden="true" /> Добавить отделение</button>
    </div>
    </section>
    <form v-if="form" class="directory-card" @submit.prevent="save">
      <h2>{{ record.id ? record.title : record.kind === 'department' ? 'Новое отделение' : 'Новый центр' }}</h2>
      <fieldset :disabled="busy">
        <label>Название <input v-model="form.title" maxlength="300" required /></label>
        <label>Краткое описание <textarea v-model="form.summary" maxlength="1000" /></label>
        <label v-if="record.kind === 'department'">График работы <input v-model="form.hours" maxlength="500" /></label>
        <button class="editor-button editor-button--primary" type="submit" :disabled="!form.title.trim() || (!dirty && Boolean(record.id))"><UIcon name="i-tabler-device-floppy" aria-hidden="true" /> Сохранить черновик</button>
        <button v-if="dirty || !record.id" class="editor-button" type="button" @click="record.id ? select(record) : (form = null, record = null)">Отменить правки</button>
      </fieldset>
    </form>
    <DirectoryPublication v-if="publicationBlock" :block="publicationBlock" :disabled="busy || dirty" />
  </section>
</template>

<style scoped>
.medical-directory-editor { display: grid; gap: 1rem; padding: 1.5rem; max-width: 60rem; }
h1 { font-size: 1.65rem; font-weight: 700; }
h2 { font-size: 1.15rem; font-weight: 650; margin-bottom: .75rem; overflow-wrap: anywhere; }
.directory-card { border: 1px solid #d5dce6; border-radius: .75rem; padding: 1rem; background: #fff; }
.directory-picker { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: end; gap: .75rem; }
.directory-picker + .directory-picker { margin-top: .75rem; }
label { display: grid; gap: .35rem; font-size: .9rem; font-weight: 600; }
fieldset { display: grid; gap: .85rem; min-width: 0; }
input, select, textarea { width: 100%; min-width: 0; border: 1px solid #aebccd; border-radius: .45rem; padding: .6rem .75rem; background: #fff; font: inherit; font-weight: 400; }
textarea { min-height: 6rem; resize: vertical; }
.medical-directory-editor :deep(.editor-button) { width: fit-content; border: 1px solid #aebccd; border-radius: .45rem; padding: .6rem .8rem; background: #fff; font-size: .9rem; font-weight: 600; }
.medical-directory-editor :deep(.editor-button--primary) { background: #ff781f; border-color: #ff781f; color: #202936; }
.medical-directory-editor :deep(.editor-button:disabled) { opacity: .48; cursor: default; }
.medical-directory-editor :deep(:focus-visible) { outline: 2px solid #ae4700; outline-offset: 2px; }
@media (max-width: 650px) {
  .medical-directory-editor { padding: 1rem; }
  .directory-picker { grid-template-columns: minmax(0, 1fr); }
}
</style>
