<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useNotificationSource } from "~/composables/useNotifications.js"
import { apiRequest } from '../../../../api/index.js'
import NewsSettings from '../../../Blocks/domain/news/NewsSettings.vue'
import News from '../../../Blocks/domain/news/News.vue'
import NewsArticle from '../../../Blocks/domain/news/NewsArticle.vue'
import { linkNewsPages } from '~/shared/news.js'

const preview = ref(false)
const previewSection = ref(null)
const selectedArticle = ref(null)
const directory = ref(null)
const items = ref([])
const previewItems = computed(() => linkNewsPages(items.value))
const busy = ref(false)
const error = ref('')
useTransportErrorSource(error)
const notice = ref('')
useNotificationSource(notice, "info")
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

async function openPreviewArticle(item) {
  selectedArticle.value = item
  await nextTick()
  previewSection.value?.focus({ preventScroll: true })
  previewSection.value?.scrollIntoView({ block: 'start' })
}

onMounted(() => request())
</script>

<template>
  <section class="news-directory">
    <h1>Новости</h1>
    <p>Публикация обновляет блоки новостей, страницу «Все новости» и отдельные страницы новостей.</p>
    <p v-if="error" role="alert" class="cms-context-error">{{ error }}</p>

    <div v-if="directory" :inert="busy">
      <div class="news-actions cms-action-bar"><button class="editor-button editor-button--primary" type="button" :disabled="!dirty && Boolean(directory.revision)" @click="request('save')"><UIcon name="i-tabler-device-floppy" aria-hidden="true" /> Сохранить черновик</button>
      <button class="editor-button" type="button" :disabled="dirty || !directory.revision || !directory.has_changes" @click="request('publish')"><UIcon name="i-tabler-world-upload" aria-hidden="true" /> Опубликовать список</button>
      <button class="editor-button" type="button" @click="preview = !preview; selectedArticle = null">
        {{ preview ? 'Вернуться к редактированию' : 'Предпросмотр архива' }}
      </button>
      </div>
      <section v-if="preview" ref="previewSection" tabindex="-1" class="news-preview" aria-label="Предпросмотр новостей">
        <p>Предпросмотр черновика</p>
        <NewsArticle v-if="selectedArticle" :item="selectedArticle">
          <template #back>
            <button type="button" class="editor-button" @click="openPreviewArticle(null)">Все новости</button>
          </template>
        </NewsArticle>
        <News v-else archive draft-preview :settings="{ items: previewItems }" @open-article="openPreviewArticle" />
      </section>
      <NewsSettings v-else :settings="{ items }" directory-mode @update-setting="updateSetting" />
    </div>
    <button v-else-if="error" class="editor-button" type="button" @click="request()">Повторить загрузку</button>
    <p v-if="busy" role="status">Подождите…</p>
  </section>
</template>

<style scoped>
.news-directory { box-sizing:border-box; padding:20px 24px; max-width:1040px; min-width:0; color:var(--editor-ink);font-size:14px;line-height:1.45 }
.news-directory h1{margin:0 0 4px;font-size:22px;line-height:1.25}.news-directory > p{margin:0 0 14px;color:var(--editor-ink-soft)}
.news-actions{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:20px}.news-actions .editor-button{display:inline-flex;align-items:center;gap:6px;min-height:36px;margin:0}
.news-directory :deep(:is(input,textarea,select,button):focus-visible),.news-directory .editor-button:focus-visible { outline:2px solid var(--editor-focus);outline-offset:2px }
.news-directory :deep(:is(input,textarea,select)) { max-width:100%;border-color:var(--editor-border);border-radius:var(--editor-radius-sm) }
@media(max-width:700px){.news-directory{padding:16px}}
</style>
