<script setup>
import { defineAsyncComponent, inject } from 'vue'
import { toEditorBlocks } from '../../../shared/pageDocument.js'
// Defer the nested page renderer to avoid a static cycle through the block registry.
const PageRenderer = defineAsyncComponent(() => import('../../rendering/PageRenderer.vue'))
const route = useRoute()
const preview = ['/builder', '/preview', '/builder-preview', '/employee-preview'].includes(route.path.replace(/\/$/, ''))
const previewEmployeeId = inject('previewEmployeeId', null)
const id = computed(() => {
  const raw = previewEmployeeId ? previewEmployeeId.value : route.path.replace(/\/$/, '') === '/preview' ? route.query.employeePreviewId : route.query.id
  return typeof raw === 'string' && /^[1-9][0-9]{0,9}$/.test(raw) ? raw : ''
})
const endpoint = computed(() => (preview ? '/api/cms/employees/' : '/api/public/employees/') + (id.value || '0') + '/')
const sharedProfile = inject('publicEmployeeProfile', null)
const { data, error, status, execute, clear } = sharedProfile ?? useFetch(endpoint, { immediate: Boolean(id.value), watch: false, retry: 0 })
if (!sharedProfile) watch(id, value => {
  if (value) execute({ dedupe: 'cancel' })
  else clear()
})
const content = computed(() => preview ? data.value?.draft?.content : data.value?.content)
const blocks = computed(() => content.value ? toEditorBlocks(content.value) : [])
useSeoMeta({ title: () => (preview ? data.value?.fields?.name : data.value?.name) || 'Профиль сотрудника' })
</script>
<template>
  <article class="employee-selected-profile">
    <p v-if="!id">{{ preview ? 'Выберите сотрудника в настройках блока конструктора.' : 'Выберите сотрудника в общем списке.' }}</p>
    <p v-else-if="status === 'pending' || status === 'idle'" role="status">Загрузка профиля…</p>
    <p v-else-if="error" role="alert">{{ preview ? 'Нет доступа к записи или сотрудник не найден.' : 'Профиль не опубликован, снят с сайта или временно недоступен.' }}</p>
    <PageRenderer v-else-if="content" :blocks="blocks" />
  </article>
</template>
<style scoped>
.employee-selected-profile{min-width:0}
/* The surrounding employees block already supplies the page gutters. */
.employee-selected-profile :deep(.preview-page > main > .content-section > .container) {
  width: 100%;
  max-width: none;
}
</style>
