<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useNotificationSource } from "~/composables/useNotifications.js"
import { apiRequest } from '../../../../api/index.js'
import ContactSettings from '../../../Blocks/domain/contacts/ContactSettings.vue'
import SiteContactSelection from './SiteContactSelection.vue'

const directory = ref(null)
const settings = ref(null)
const busy = ref(false)
const error = ref('')
useTransportErrorSource(error)
const notice = ref('')
useNotificationSource(notice, "info")
const dirty = computed(() => JSON.stringify(settings.value) !== JSON.stringify(directory.value?.draft?.data ?? null))
const section = ref('directory')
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
    <nav class="contact-sections" aria-label="Разделы контактов">
      <button type="button" :aria-current="section === 'directory' ? 'page' : undefined" @click="section='directory'"><UIcon name="i-tabler-address-book" aria-hidden="true" /> Общий список</button>
      <button type="button" :aria-current="section === 'site' ? 'page' : undefined" @click="section='site'"><UIcon name="i-tabler-layout" aria-hidden="true" /> Шапка и подвал</button>
    </nav>
    <p v-if="error" role="alert" class="cms-context-error">{{ error }}</p>
    
    <div v-if="settings" :inert="busy">
      <button class="editor-button editor-button--primary" type="button" :disabled="!dirty && Boolean(directory.revision)" @click="request('save')"><UIcon name="i-tabler-device-floppy" aria-hidden="true" /> Сохранить черновик</button>
      <button class="editor-button" type="button" :disabled="dirty || !directory.revision || !directory.has_changes" @click="request('publish')"><UIcon name="i-tabler-world-upload" aria-hidden="true" /> Опубликовать справочник</button>
      <ContactSettings v-if="section === 'directory'" type="contactDirectory" :block-id="directory.draft.id" :settings="settings" directory-mode @update-setting="updateSetting" />
      <SiteContactSelection v-else :settings="settings" @update-setting="updateSetting" />
    </div>
    <p v-else-if="directory">Добавьте основной справочник в редакторе страницы «Контакты», чтобы начать работу со списком.</p>
    <button v-else-if="error" class="editor-button" type="button" @click="request()">Повторить загрузку</button>
    <p v-if="busy" role="status">Подождите…</p>
  </section>
</template>

<style scoped>
.contact-directory-editor { box-sizing:border-box;padding:24px;max-width:1020px;min-width:0;color:var(--editor-ink);font-size:14px;line-height:1.5 }
.contact-directory-editor :deep(:is(input,textarea,select)){box-sizing:border-box;max-width:100%;border-color:var(--editor-border);border-radius:var(--editor-radius-sm)}
.contact-directory-editor :deep(:is(input,textarea,select,button):focus-visible){outline:2px solid var(--editor-focus);outline-offset:2px}
.contact-directory-editor h1{font-size:26px;line-height:1.25;font-weight:700;margin:0 0 8px}
.contact-directory-editor>p{margin:0 0 16px;color:var(--editor-ink-soft)}
.contact-directory-editor .editor-button { display:inline-flex;align-items:center;gap:6px;min-height:36px;margin: .5rem .5rem .75rem 0; }
.contact-sections{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}.contact-sections button{display:inline-flex;align-items:center;gap:6px;padding:9px 14px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);background:var(--editor-surface);color:var(--editor-ink);font:inherit;font-weight:600;cursor:pointer}.contact-sections button[aria-current]{background:var(--editor-selected);border-color:var(--editor-selected-border)}.contact-sections button:focus-visible{outline:2px solid var(--editor-focus);outline-offset:2px}@media(max-width:700px){.contact-directory-editor{padding:16px}.contact-sections button{flex:1 1 180px}}
</style>
