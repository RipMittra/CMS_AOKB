<script setup>
import { apiRequest } from '../../../../api/index.js'
import ContactSettings from '../../../Blocks/domain/contacts/ContactSettings.vue'

const directory = ref(null)
const settings = ref(null)
const busy = ref(false)
const error = ref('')
const notice = ref('')
const dirty = computed(() => JSON.stringify(settings.value) !== JSON.stringify(directory.value?.draft?.data ?? null))
defineExpose({ hasUnsaved: () => dirty.value || busy.value })

async function request(action) {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    directory.value = await apiRequest('/cms/contact-directory/', action ? {
      method: 'POST',
      body: JSON.stringify({ action, revision: directory.value.revision, ...(action === 'save' ? { data: settings.value } : {}) }),
    } : undefined)
    settings.value = directory.value.draft?.data ?? null
    if (action) notice.value = action === 'save' ? 'Черновик сохранён.' : 'Справочник опубликован.'
  } catch (failure) {
    error.value = failure.message
  } finally {
    busy.value = false
  }
}

function updateSetting(key, value) {
  settings.value = { ...settings.value, [key]: value }
}

onMounted(() => request())
</script>

<template>
  <section class="contact-directory-editor">
    <h1>Контакты</h1>
    <p>Публикация обновляет общий справочник на сайте и список контактов для выбора в услугах и кнопках.</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="notice" role="status">{{ notice }}</p>
    <div v-if="settings" :inert="busy">
      <button class="editor-button" type="button" :disabled="!dirty && Boolean(directory.revision)" @click="request('save')">Сохранить черновик</button>
      <button class="editor-button" type="button" :disabled="dirty || !directory.revision || !directory.has_changes" @click="request('publish')">Опубликовать справочник</button>
      <ContactSettings type="contactDirectory" :block-id="directory.draft.id" :settings="settings" directory-mode @update-setting="updateSetting" />
    </div>
    <p v-else-if="directory">Добавьте основной справочник в редакторе страницы «Контакты», чтобы начать работу со списком.</p>
    <button v-else-if="error" class="editor-button" type="button" @click="request()">Повторить загрузку</button>
    <p v-if="busy" role="status">Подождите…</p>
  </section>
</template>

<style scoped>
.contact-directory-editor { padding: 1.5rem; max-width: 60rem; }
.editor-button { margin: .5rem .5rem .75rem 0; }
</style>
