<script setup>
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
const nextOffset = ref(null)
const busy = ref(false)
const error = ref('')

async function load(more = false) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  const term = more ? requestedQuery.value : query.value.trim()
  try {
    const data = await apiRequest('/cms/employee-directory/?q=' + encodeURIComponent(term) + '&offset=' + (more ? nextOffset.value : 0) + (props.canEdit ? '&management=true' : ''))
    employees.value = more ? [...employees.value, ...data.items] : data.items
    requestedQuery.value = term
    nextOffset.value = data.next_offset
  } catch {
    error.value = 'Не удалось загрузить список сотрудников. Повторите поиск.'
  } finally {
    busy.value = false
  }
}

onMounted(() => load())
</script>

<template>
  <section class="employee-directory">
    <h1>Сотрудники</h1>
    <EmployeeProfileForm v-if="editing" ref="editor" :page-id="selectedPage"
      @saved="load()" @close="editing=false;load()" />
    <template v-else>
    <p>После публикации профиль можно выбрать для услуги или страницы.</p>
    <button v-if="canEdit" type="button" class="primary" @click="edit()"><UIcon name="i-tabler-user-plus" aria-hidden="true" /> Добавить сотрудника</button>
    <form @submit.prevent="load()">
      <label>Имя, должность или отделение
        <input v-model="query" type="search" maxlength="200" />
      </label>
      <button type="submit" :disabled="busy"><UIcon name="i-tabler-search" aria-hidden="true" /> Найти</button>
    </form>
    <p v-if="busy" role="status">Загрузка профилей…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <p v-else-if="!employees.length">{{ requestedQuery ? 'Подходящие профили не найдены.' : 'Профилей пока нет.' }}</p>
    <ul class="employee-directory-list">
      <li v-for="employee in employees" :key="employee.id">
        <strong>{{ employee.name }}</strong>
        <p v-if="employee.state">{{ employee.state }}</p>
        <p v-if="employee.position || employee.department">{{ [employee.position, employee.department].filter(Boolean).join(' · ') }}</p>
        <div class="employee-directory-actions">
          <a v-if="canEdit" :href="'/employee-preview?id=' + employee.employeeId" target="_blank" rel="noopener">Предпросмотр профиля</a>
          <a v-if="employee.linkUrl" :href="employee.linkUrl" target="_blank" rel="noopener">Открыть на сайте</a>
          <button v-if="canEdit" type="button" @click="edit(employee.employeeId)"><UIcon name="i-tabler-edit" aria-hidden="true" /> Редактировать профиль</button>
        </div>
      </li>
    </ul>
    <button v-if="nextOffset !== null" type="button" :disabled="busy" @click="load(true)">Показать ещё</button>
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
.employee-directory-list li{padding:14px 0;border-bottom:1px solid var(--editor-border,#dbe0e8)}
a{text-decoration:underline}
.primary{background:var(--editor-accent);border-color:var(--editor-accent);font-weight:600}
@media(max-width:700px){.employee-directory{padding:16px}}
</style>
