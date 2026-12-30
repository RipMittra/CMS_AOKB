<script setup>
import { employeeListQuery } from '~/shared/breadcrumbs.js'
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
const parameters = computed(() => ({ q: value('q'), department: value('department'), offset: value('offset') || '0', ...(draftPreview.value ? { management: 'true' } : {}) }))
const endpoint = computed(() => draftPreview.value ? '/api/cms/employee-directory/' : '/api/public/employees/')
const { data, error, status, refresh } = await useFetch(endpoint, {
  query: parameters, retry: 0,
})
watch(activeQuery, () => { query.value = value('q') })
const settings = computed(() => ({ items: (data.value?.items || []).map(item => ({
  ...item, linkUrl: draftPreview.value ? '/employee-preview?id=' + item.employeeId : '/employee/?' + new URLSearchParams({ id: String(item.employeeId), ...employeeListQuery(parameters.value) }).toString(),
})) }))
function search(reset = false) {
  const next = reset ? {} : {
    ...(value('department') ? { department: value('department') } : {}),
    ...(query.value.trim() ? { q: query.value.trim() } : {}),
  }
  select(next)
}
function select(next) {
  if (!navigation?.enabled.value) { local.value = next; return }
  const { q, department, offset, ...rest } = route.query
  router.push({ path: route.path, query: { ...rest, ...next } })
}
function changePage(offset) {
  select(employeeListQuery({ ...parameters.value, offset: String(offset) }))
}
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
.specialists-page{width:100%;min-width:0;margin:0;padding:0;text-align:left;color:var(--brand-graphite,#313b48)}
h1{font-size:2rem;margin:0 0 16px}
.specialists-search{display:flex;flex-wrap:wrap;gap:12px;align-items:end;margin:24px 0}
label{display:grid;gap:6px;max-width:100%;min-width:0;flex:1 1 100%}
input,button{min-height:44px;padding:10px 12px;border:1px solid var(--brand-gray,#dbe0e8);border-radius:6px;background:white;color:inherit;font:inherit;max-width:100%}
input{width:100%;min-width:0}button{cursor:pointer}button[type=submit]{background:var(--brand-orange,#ff6f15)}
.specialists-pagination{display:flex;flex-wrap:wrap;gap:24px;margin-top:24px}
a{color:var(--brand-orange-dark,#a74400);text-decoration:underline}
</style>
