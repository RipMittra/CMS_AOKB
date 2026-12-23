<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { ref } from 'vue'
import { apiRequest } from '../../../../api/index.js'

const props = defineProps({ items: { type: Array, required: true }, initialQuery: { type: String, default: '' } })
const emit = defineEmits(['select'])
const query = ref(props.initialQuery)
const results = ref(null)
const busy = ref(false)
const error = ref('')
useTransportErrorSource(error)

async function search() {
  busy.value = true
  error.value = ''
  try {
    const data = await apiRequest('/cms/employee-directory/?q=' + encodeURIComponent(query.value.trim()))
    results.value = data.items.map(({ employeeId, ...employee }) => employee)
  } catch {
    results.value = null
    error.value = 'Не удалось загрузить список специалистов.'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <details @toggle="$event.target.open && props.initialQuery && results === null && search()">
    <summary>Выбрать сотрудника из списка</summary>
    <p>Выбранная карточка будет показывать опубликованные сведения общего профиля. Его публикация обновляет связанные карточки; снятие с сайта скрывает их.</p>
    <label>Имя, должность или отделение
      <input v-model="query" type="search" maxlength="200" @keydown.enter.prevent="search" />
    </label>
    <button type="button" :disabled="busy" @click="search">Найти специалистов</button>
    <p v-if="error" role="alert" class="cms-context-error">{{ error }}</p>
    <p v-if="results?.length === 0" role="status">Подходящих опубликованных профилей нет.</p>
    <ul v-if="results?.length">
      <li v-for="employee in results" :key="employee.id">
        <button type="button" :disabled="props.items.some(item => item.id === employee.id)" @click="emit('select', employee)">
          {{ [employee.name, employee.position, employee.department].filter(Boolean).join(' · ') }}
        </button>
      </li>
    </ul>
  </details>
</template>
