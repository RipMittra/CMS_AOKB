<script setup>
import { computed } from 'vue'
import { directorySourceUrl } from '../../../../shared/blocks/directoryLink.js'
const props = defineProps({ record: { type: Object, required: true } })
const sourceUrl = computed(() => directorySourceUrl(props.record.source_url))
const checked = computed(() => {
  const date = new Date(props.record.source_checked_at)
  return props.record.source_checked_at && Number.isFinite(date.getTime()) ? date.toLocaleDateString('ru-RU') : null
})
</script>

<template>
  <details class="source-info">
    <summary>Источник и сверка сведений</summary>
    <a v-if="sourceUrl" :href="sourceUrl" target="_blank" rel="noopener noreferrer">Открыть источник в новой вкладке</a>
    <p v-else>Ссылка на источник не указана или непригодна для открытия. Сверьте сведения с ответственным сотрудником.</p>
    <p>{{ checked ? `Источник получен: ${checked}` : 'Дата получения источника не указана.' }}</p>
    <p v-if="record.source_note">{{ record.source_note }}</p>
    <p>Дата получения не подтверждает актуальность или согласование. Проверьте название, описание, режим работы и состав отделений перед публикацией.</p>
  </details>
</template>

<style scoped>
.source-info {display:grid;gap:6px;padding:8px;border:1px solid var(--editor-border);border-radius:6px;font-size:13px;overflow-wrap:anywhere}
summary {cursor:pointer;font-weight:600}p {margin:6px 0}a {color:var(--editor-accent);text-decoration:underline}
summary:focus-visible,a:focus-visible {outline:2px solid var(--editor-accent);outline-offset:3px}
</style>
