<script setup>
import { inject, ref, onMounted, onBeforeUnmount } from 'vue'
import { apiRequest } from '../../../api/index.js'
const selected = inject('previewEmployeeId')
const query = ref(''), rows = ref([]), total = ref(0), offset = ref(0), next = ref(null)
const busy = ref(false), error = ref(''), activeQuery = ref('')
let controller
async function load(start = 0, term = query.value.trim()) {
  controller?.abort()
  const request = new AbortController()
  controller = request
  busy.value = true; error.value = ''
  try {
    const data = await apiRequest('/cms/employee-directory/?' + new URLSearchParams({ management: 'true', q: term, offset: String(start) }), { signal: request.signal })
    if (request.signal.aborted) return
    rows.value = data.items; total.value = data.total; offset.value = data.offset; next.value = data.next_offset; activeQuery.value = term
  } catch (e) {
    if (!request.signal.aborted) error.value = e.message || 'Не удалось загрузить сотрудников.'
  } finally { if (!request.signal.aborted) busy.value = false }
}
onMounted(() => load())
onBeforeUnmount(() => controller?.abort())
</script>
<template>
  <section class="preview-picker">
    <strong>Предпросмотр сотрудника</strong>
    <p>Выбор действует только в конструкторе и предпросмотре. Не сохраняется в странице.</p>
    <form @submit.prevent="load()">
      <label>Поиск по ФИО, должности или подразделению<input v-model="query" type="search" maxlength="200" /></label>
      <button type="submit">Найти</button>
    </form>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="busy" role="status">Загрузка…</p>
    <template v-else-if="!error">
      <p>{{ total ? `${offset + 1}–${offset + rows.length} из ${total}` : 'Сотрудники не найдены' }}</p>
      <ul><li v-for="row in rows" :key="row.employeeId"><button type="button" :aria-pressed="selected === String(row.employeeId)" @click="selected = String(row.employeeId)"><strong>{{ row.name }}</strong><small>{{ row.position }} · {{ row.state }}</small></button></li></ul>
      <div class="picker-nav"><button type="button" :disabled="offset === 0" @click="load(Math.max(0, offset - 20), activeQuery)">Назад</button><button type="button" :disabled="next === null" @click="load(next, activeQuery)">Далее</button></div>
    </template>
    <button v-if="selected" type="button" @click="selected = ''">Сбросить выбор</button>
  </section>
</template>
<style scoped>
.preview-picker{display:grid;gap:8px;min-width:0}.preview-picker p{margin:0;font-size:12px}.preview-picker form{display:grid;gap:6px}.preview-picker ul{list-style:none;padding:0;margin:0;max-height:300px;overflow:auto;display:grid;gap:4px}.preview-picker li button{width:100%;text-align:left;overflow-wrap:anywhere;white-space:normal}.preview-picker small{display:block;font-weight:400}.preview-picker button[aria-pressed=true]{border-color:var(--brand-orange,#ff6f15);background:#fff0e3}.picker-nav{display:flex;gap:8px}
</style>
