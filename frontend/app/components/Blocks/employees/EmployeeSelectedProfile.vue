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
const { data, error, status, execute, clear } = useFetch(endpoint, { immediate: Boolean(id.value), watch: false, retry: 0 })
watch(id, value => {
  if (value) execute({ dedupe: 'cancel' })
  else clear()
})
const content = computed(() => preview ? data.value?.draft?.content : data.value?.content)
const blocks = computed(() => content.value ? toEditorBlocks(content.value) : [])
const hasHeading = computed(() => blocks.value.find(block => !block.hidden)?.type === 'heading')
const back = computed(() => ({ path: '/specialists/', query: Object.fromEntries(['q', 'department', 'offset'].filter(key => typeof route.query[key] === 'string').map(key => [key, route.query[key]])) }))
useSeoMeta({ title: () => (preview ? data.value?.fields?.name : data.value?.name) || 'Профиль сотрудника' })
</script>
<template>
  <article class="employee-selected-profile">
    <NuxtLink v-if="!preview && !hasHeading" class="employee-back" :to="back"><span aria-hidden="true"></span> Все специалисты</NuxtLink>
    <p v-if="!id">{{ preview ? 'Выберите сотрудника в настройках блока конструктора.' : 'Выберите сотрудника в общем списке.' }}</p>
    <p v-else-if="status === 'pending' || status === 'idle'" role="status">Загрузка профиля…</p>
    <p v-else-if="error" role="alert">{{ preview ? 'Нет доступа к записи или сотрудник не найден.' : 'Профиль не опубликован, снят с сайта или временно недоступен.' }}</p>
    <PageRenderer v-else-if="content" :blocks="blocks">
      <template v-if="!preview && hasHeading" #after-first>
        <NuxtLink class="employee-back" :to="back"><span aria-hidden="true"></span> Все специалисты</NuxtLink>
      </template>
    </PageRenderer>
  </article>
</template>
<style scoped>
.employee-selected-profile{min-width:0}.employee-back{display:flex;align-items:center;gap:8px;width:fit-content;max-width:100%;min-height:44px;margin:0 0 12px;text-decoration:none;color:var(--brand-graphite,#313b48);font-weight:600}
.employee-back span{width:9px;height:9px;border-left:2px solid var(--brand-orange-dark,#d95b00);border-bottom:2px solid var(--brand-orange-dark,#d95b00);transform:rotate(45deg)}.employee-back:hover{text-decoration:underline}.employee-back:focus-visible{outline:2px solid var(--brand-orange,#ff6f15);outline-offset:4px}
/* The surrounding employees block already supplies the page gutters. */
.employee-selected-profile :deep(.preview-page > main > .content-section > .container) {
  width: 100%;
  max-width: none;
}
</style>
