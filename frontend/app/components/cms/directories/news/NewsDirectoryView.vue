<script setup>
import { apiRequest } from '../../../../api/index.js'
import NewsSettings from '../../../Blocks/domain/news/NewsSettings.vue'

const directory = ref(null)
const items = ref([])
const busy = ref(false)
const error = ref('')
const notice = ref('')
const dirty = computed(() => directory.value && JSON.stringify(items.value) !== JSON.stringify(directory.value.items))
defineExpose({ hasUnsaved: () => Boolean(dirty.value || busy.value) })

async function request(action) {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    directory.value = await apiRequest('/cms/news/', action ? {
      method: 'POST',
      body: JSON.stringify({ action, revision: directory.value.revision, ...(action === 'save' ? { items: items.value } : {}) }),
    } : undefined)
    items.value = directory.value.items
    if (action) notice.value = action === 'save' ? 'Черновик сохранён.' : 'Список новостей опубликован.'
  } catch (failure) {
    error.value = failure.message
  } finally {
    busy.value = false
  }
}

function updateSetting(key, value) {
  if (key === 'items') items.value = value
}

onMounted(() => request())
</script>

<template>
  <section class="news-directory">
    <h1>Новости</h1>
    <p>Публикация обновляет список новостей на главной странице.</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="notice" role="status">{{ notice }}</p>
    <div v-if="directory" :inert="busy">
      <button class="editor-button" type="button" :disabled="!dirty && Boolean(directory.revision)" @click="request('save')">Сохранить черновик</button>
      <button class="editor-button" type="button" :disabled="dirty || !directory.revision || !directory.has_changes" @click="request('publish')">Опубликовать список</button>
      <NewsSettings :settings="{ items }" directory-mode @update-setting="updateSetting" />
    </div>
    <button v-else-if="error" class="editor-button" type="button" @click="request()">Повторить загрузку</button>
    <p v-if="busy" role="status">Подождите…</p>
  </section>
</template>

<style scoped>
.news-directory { padding: 1.5rem; max-width: 60rem; }
.editor-button { margin: .5rem .5rem .75rem 0; }
</style>
