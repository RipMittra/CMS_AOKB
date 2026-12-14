<script setup>
import { defineAsyncComponent } from 'vue'
import { toEditorBlocks } from '../../../shared/pageDocument.js'
import { apiRequest } from '../../../api/index.js'
// Defer the nested page renderer to avoid a static cycle through the block registry.
const PageRenderer = defineAsyncComponent(() => import('../../rendering/PageRenderer.vue'))
const route = useRoute()
const preview = ['/builder', '/preview', '/builder-preview', '/employee-preview'].includes(route.path.replace(/\/$/, ''))
const chosen = ref(preview && typeof route.query.id === 'string' ? route.query.id : ''), candidates = ref([]), directoryError = ref('')
const id = computed(() => {
  const raw = preview ? chosen.value : route.query.id
  return typeof raw === 'string' && /^[1-9][0-9]{0,9}$/.test(raw) ? raw : ''
})
const endpoint = computed(() => (preview ? '/api/cms/employees/' : '/api/public/employees/') + (id.value || '0') + '/')
const { data, error, status, execute, clear } = useFetch(endpoint, { immediate: Boolean(id.value), watch: false, retry: 0 })
watch(id, value => {
  if (value) execute({ dedupe: 'cancel' })
  else clear()
})
const content = computed(() => preview ? data.value?.draft?.content : data.value?.content)
const back = computed(() => ({ path: '/specialists/', query: Object.fromEntries(['q', 'department', 'offset'].filter(key => typeof route.query[key] === 'string').map(key => [key, route.query[key]])) }))
onMounted(async () => {
  if (!preview) return
  try {
    const result = await apiRequest('/cms/employee-directory/?management=true')
    candidates.value = result.items
    if (!id.value && result.items[0]) chosen.value = String(result.items[0].employeeId)
  } catch (failure) { directoryError.value = failure.message }
})
useSeoMeta({ title: () => (preview ? data.value?.fields?.name : data.value?.name) || 'Профиль сотрудника' })
</script>
<template>
  <article class="employee-selected-profile">
    <template v-if="preview">
      <p>Предпросмотр записи справочника в общем шаблоне. Публикация не изменяется.</p>
      <label>Сотрудник для предпросмотра
        <select v-model="chosen"><option value="">Выберите сотрудника</option><option v-for="item in candidates" :key="item.employeeId" :value="String(item.employeeId)">{{ item.name }}</option></select>
      </label>
      <p v-if="directoryError" role="alert">{{ directoryError }}</p>
    </template>
    <NuxtLink v-else :to="back">Все специалисты</NuxtLink>
    <p v-if="!id">Выберите сотрудника в общем списке.</p>
    <p v-else-if="status === 'pending' || status === 'idle'" role="status">Загрузка профиля…</p>
    <p v-else-if="error" role="alert">{{ preview ? 'Нет доступа к записи или сотрудник не найден.' : 'Профиль не опубликован, снят с сайта или временно недоступен.' }}</p>
    <PageRenderer v-else-if="content" :blocks="toEditorBlocks(content)" />
  </article>
</template>
<style scoped>
.employee-selected-profile{padding:24px;min-width:0}label{display:grid;gap:8px;margin:12px 0}select{max-width:100%;padding:10px;border:1px solid #dbe0e8;border-radius:6px;color-scheme:light;background:#fff;color:#313b48}option{background:#fff;color:#313b48}a{text-decoration:underline}
</style>
