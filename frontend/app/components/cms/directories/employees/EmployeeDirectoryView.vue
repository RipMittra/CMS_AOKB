<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useConfirmDialog } from "~/composables/useConfirmDialog.js"
const { ask: confirmAction } = useConfirmDialog()
import { useNotificationSource } from "~/composables/useNotifications.js"
import { createUuid } from '../../../../shared/cryptoCompat.js'
import { onMounted, ref } from 'vue'
import { apiRequest } from '../../../../api/index.js'
import EmployeeProfileForm from './EmployeeProfileForm.vue'

const props = defineProps({ canEdit: Boolean })
const editor = ref(null)
const editing = ref(false)
const selectedPage = ref(null)
defineExpose({ hasUnsaved: () => editor.value?.hasUnsaved() ?? false })
function edit(pageId = null) {
  selectedPage.value = pageId
  editing.value = true
}
const query = ref('')
const requestedQuery = ref('')
const employees = ref([])
const offset = ref(0)
const total = ref(0)
const pageSize = props.canEdit ? 20 : 50
const summary = ref(null)
const busy = ref(false)
const publishing = ref(false)
const error = ref('')
useTransportErrorSource(error)
const notice = ref('')
useNotificationSource(notice, "info")

async function load(nextOffset = offset.value, term = requestedQuery.value) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    const data = await apiRequest('/cms/employee-directory/?q=' + encodeURIComponent(term) + '&offset=' + nextOffset + (props.canEdit ? '&management=true' : ''))
    employees.value = data.items
    requestedQuery.value = term
    offset.value = nextOffset
    total.value = data.total
  } catch {
    error.value = 'Не удалось загрузить список сотрудников. Повторите поиск.'
  } finally {
    busy.value = false
  }
}

async function refreshSummary() {
  if (!props.canEdit) return
  try { summary.value = await apiRequest('/cms/employees/bulk-publish/') }
  catch { summary.value = null }
}
function search() { load(0, query.value.trim()) }
async function publishAll() {
  if (!summary.value?.pending || publishing.value || busy.value) return
  const count = summary.value.pending
  if (!await confirmAction(`Записей к публикации: ${count}. Опубликовать их? Профили появятся на сайте и станут доступны в связанных карточках. Проверьте содержимое черновиков перед публикацией.`)) return
  publishing.value = true
  error.value = ''
  notice.value = ''
  try {
    const result = await apiRequest('/cms/employees/bulk-publish/', {
      method: 'POST', body: JSON.stringify({ operation_id: createUuid(), expected_pending: count }),
    })
    notice.value = `Опубликовано профилей: ${result.published}. Состав подборок на страницах меняется при отдельной публикации этих страниц.`
    await refreshSummary()
    await load(offset.value)
  } catch (failure) { error.value = failure.message || 'Не удалось опубликовать профили.' }
  finally { publishing.value = false }
}
onMounted(() => { load(0, ''); refreshSummary() })
</script>

<template>
  <section class="employee-directory">
    <h1>Сотрудники</h1>
    <EmployeeProfileForm v-if="editing" ref="editor" :page-id="selectedPage"
      @saved="load(offset);refreshSummary()" @close="editing=false;load(offset);refreshSummary()" />
    <template v-else>
    <p>После публикации профиль можно выбрать для услуги или страницы.</p>
    <button v-if="canEdit" type="button" class="primary" @click="edit()"><UIcon name="i-tabler-user-plus" aria-hidden="true" /> Добавить сотрудника</button>
    <div v-if="canEdit && summary" class="publication-panel">
      <p>В справочнике {{ summary.total }} сотрудников. Ожидают публикации или обновления: {{ summary.pending }}.</p>
      <button type="button" :disabled="!summary.pending || publishing || busy" @click="publishAll">{{ publishing ? 'Публикация…' : 'Опубликовать все ожидающие профили' }}</button>
      <button type="button" :disabled="publishing || busy" @click="refreshSummary">Обновить количество</button>
    </div>

    <form @submit.prevent="search">
      <label>Имя, должность или отделение
        <input v-model="query" type="search" maxlength="200" />
      </label>
      <button type="submit" :disabled="busy || publishing"><UIcon name="i-tabler-search" aria-hidden="true" /> Найти</button>
    </form>
    <p v-if="busy" role="status">Загрузка профилей…</p>
    <p v-if="error" role="alert" class="cms-context-error">{{ error }}</p>
    <p v-else-if="!employees.length">{{ requestedQuery ? 'Подходящие профили не найдены.' : 'Профилей пока нет.' }}</p>
    <p v-else>Показаны {{ offset + 1 }}–{{ Math.min(offset + pageSize, total) }} из {{ total }}.</p>
    <ul class="employee-directory-list">
      <li v-for="employee in employees" :key="employee.id">
        <strong>{{ employee.name }}</strong>
        <p v-if="employee.state">{{ employee.state }}</p>
        <p v-if="employee.position || employee.department">{{ [employee.position, employee.department].filter(Boolean).join(' · ') }}</p>
        <div class="employee-directory-actions">
          <a v-if="canEdit" :href="'/employee-preview?id=' + employee.employeeId" target="_blank" rel="noopener">Предпросмотр профиля</a>
          <a v-if="employee.is_active || !canEdit" :href="employee.linkUrl" target="_blank" rel="noopener">Открыть на сайте</a>
          <button v-if="canEdit" type="button" @click="edit(employee.employeeId)"><UIcon name="i-tabler-edit" aria-hidden="true" /> Редактировать профиль</button>
        </div>
      </li>
    </ul>
    <nav v-if="total > pageSize" class="pagination" aria-label="Страницы сотрудников">
      <button type="button" :disabled="busy || publishing || offset === 0" @click="load(Math.max(0, offset - pageSize))">Назад</button>
      <span>Страница {{ Math.floor(offset / pageSize) + 1 }} из {{ Math.ceil(total / pageSize) }}</span>
      <button type="button" :disabled="busy || publishing || offset + pageSize >= total" @click="load(offset + pageSize)">Далее</button>
    </nav>
    </template>
  </section>
</template>

<style scoped>
.employee-directory{box-sizing:border-box;padding:24px;max-width:900px;min-width:0;color:var(--editor-ink)}
h1{font-size:26px;font-weight:600}
form,.employee-directory-actions{display:flex;flex-wrap:wrap;gap:12px;align-items:end;margin:12px 0}
label{display:grid;gap:5px}
input,button{box-sizing:border-box;max-width:100%;padding:8px 12px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);background:var(--editor-surface);color:inherit;font:inherit}
input:focus-visible,button:focus-visible,a:focus-visible{outline:2px solid var(--editor-focus);outline-offset:2px}
.employee-directory-list{list-style:none;padding:0}
.employee-directory-list li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 12px;padding:8px 0;border-bottom:1px solid var(--editor-border,#dbe0e8)}
a{text-decoration:underline}
.primary{background:var(--editor-accent);border-color:var(--editor-accent);font-weight:600}
.pagination{display:flex;align-items:center;gap:12px;margin:20px 0}.publication-panel{padding:14px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);margin:16px 0}
@media(max-width:700px){.employee-directory{padding:16px}}
.employee-directory-list li > :is(strong,p){grid-column:1;margin:0;overflow-wrap:anywhere}
.employee-directory-list li > p{font-size:.875em;color:var(--editor-ink-soft)}
.employee-directory-list .employee-directory-actions{grid-column:2;grid-row:1 / span 3;align-self:center;justify-content:flex-end;align-items:center;margin:0;gap:8px;max-width:22rem}
@media(max-width:850px){.employee-directory-list li{display:block}.employee-directory-list .employee-directory-actions{justify-content:flex-start;margin-top:6px}}
</style>
