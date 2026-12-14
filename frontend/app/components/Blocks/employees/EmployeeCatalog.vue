<script setup>
import Employees from './Employees.vue'

const props = defineProps({ settings: { type: Object, default: () => ({}) } })
const navigation = inject('pageBlockNavigation', null)
const local = ref({})
const route = useRoute()
const previewAvailable = ['/preview', '/builder', '/builder-preview'].includes(route.path.replace(/\/$/, ''))
const previewPreference = useState('employee-draft-preview', () => false)
const draftPreview = computed({ get: () => previewAvailable && previewPreference.value, set: value => { previewPreference.value = value } })
const router = useRouter()
const activeQuery = computed(() => navigation?.enabled.value ? route.query : local.value)
const value = key => typeof activeQuery.value[key] === 'string' ? activeQuery.value[key] : ''
const query = ref(value('q'))
const department = ref(value('department'))
const parameters = computed(() => ({ q: value('q'), department: value('department'), offset: value('offset') || '0', ...(draftPreview.value ? { management: 'true' } : {}) }))
const endpoint = computed(() => draftPreview.value ? '/api/cms/employee-directory/' : '/api/public/employees/')
const { data, error, status, refresh } = await useFetch(endpoint, {
  query: parameters, retry: 0,
})
watch(activeQuery, () => { query.value = value('q'); department.value = value('department') })
const settings = computed(() => ({ items: (data.value?.items || []).map(item => ({
  ...item, linkUrl: draftPreview.value ? '/employee-preview?id=' + item.employeeId : '/employee/?' + new URLSearchParams({ id: String(item.employeeId), q: parameters.value.q, department: parameters.value.department, offset: parameters.value.offset }).toString(),
})) }))
function search(reset = false) {
  const next = reset ? {} : {
    ...(query.value.trim() ? { q: query.value.trim() } : {}),
    ...(department.value ? { department: department.value } : {}),
  }
  select(next)
}
function select(next) {
  if (!navigation?.enabled.value) { local.value = next; return }
  router.push({ path: route.path, query: next })
}
function changePage(offset) { select({ ...activeQuery.value, offset: String(offset) }) }
</script>

<template>
  <article class="specialists-page">
    <button v-if="previewAvailable" type="button" @click="draftPreview = !draftPreview">{{ draftPreview ? 'Показать опубликованный список' : 'Показать черновики для проверки' }}</button>
    <p v-if="draftPreview" role="status">Предпросмотр записей справочника, включая черновики. Доступен редактору; публикации не меняются.</p>
    <h2 v-if="props.settings.title">{{ props.settings.title }}</h2>
    <p v-if="props.settings.description">{{ props.settings.description }}</p>
    <form class="specialists-search" @submit.prevent="search()">
      <label>ФИО, должность или подразделение
        <input v-model="query" type="search" maxlength="200" />
      </label>
      <label>Подразделение
        <select v-model="department">
          <option value="">Все подразделения</option>
          <option v-for="unit in data?.departments || []" :key="unit" :value="unit">{{ unit }}</option>
        </select>
      </label>
      <button type="submit">Найти</button>
      <button type="button" @click="search(true)">Сбросить</button>
    </form>
    <p v-if="status === 'pending'" role="status">Загрузка специалистов…</p>
    <div v-else-if="error" role="alert">
      <p>Не удалось загрузить список специалистов.</p>
      <button type="button" @click="refresh()">Повторить</button>
    </div>
    <template v-else>
      <Employees v-if="data?.items?.length" :settings="settings" public-items />
      <p v-else role="status">{{ value('q') || value('department') || value('offset') ? 'Специалисты не найдены. Измените условия поиска.' : 'Профили специалистов пока не опубликованы.' }}</p>
      <nav class="specialists-pagination" aria-label="Страницы списка специалистов">
        <button v-if="Number(parameters.offset) > 0" type="button" @click="changePage(Math.max(0, Number(parameters.offset) - 50))">Предыдущая страница</button>
        <button v-if="data?.next_offset != null" type="button" @click="changePage(data.next_offset)">Следующая страница</button>
      </nav>
    </template>
  </article>
</template>

<style scoped>
.specialists-page{max-width:1200px;margin:0 auto;padding:24px;color:var(--brand-graphite,#313b48)}
h1{font-size:2rem;margin:0 0 16px}
.specialists-search{display:flex;flex-wrap:wrap;gap:12px;align-items:end;margin:24px 0}
label{display:grid;gap:6px;max-width:100%;flex:1 1 260px}
input,select,button{min-height:44px;padding:10px 12px;border:1px solid var(--brand-gray,#dbe0e8);border-radius:6px;background:white;color:inherit;font:inherit;max-width:100%}
button{cursor:pointer}button[type=submit]{background:var(--brand-orange,#ff6f15)}
.specialists-pagination{display:flex;flex-wrap:wrap;gap:24px;margin-top:24px}
a{color:var(--brand-orange-dark,#a74400);text-decoration:underline}
</style>
