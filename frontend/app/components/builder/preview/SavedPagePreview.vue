<script setup>
import { getPage } from '~/api/pages.js'
import { toEditorBlocks } from '~/shared/pageDocument.js'
import { isContactsPage } from '~/shared/contactDirectory.js'
import PageRenderer from '~/components/rendering/PageRenderer.vue'
import SiteShell from '~/components/site/SiteShell.vue'

// Read the server snapshot without loading or replacing the local editor state.
const id = useRoute().query.saved
const draft = shallowRef(null)
const failed = ref(false)
const blocks = computed(() => draft.value ? toEditorBlocks(draft.value.content) : [])
const preview = useNewsPreviewBlocks(blocks)
provide('isContactsPage', computed(() => !!draft.value && isContactsPage(draft.value)))
onMounted(async () => {
  try {
    if (typeof id !== 'string' || !/^[1-9]\d*$/.test(id)) throw new Error()
    draft.value = (await getPage(id)).draft
  } catch {
    failed.value = true
  }
})
</script>

<template>
  <p v-if="failed" role="alert">Не удалось открыть сохранённый черновик. Проверьте доступ к странице.</p>
  <template v-else-if="draft">
    <p>Сохранённый на сервере черновик · {{ draft.title }}. Локальные правки не показаны.</p>
    <SiteShell><PageRenderer :blocks="preview" /></SiteShell>
  </template>
  <p v-else>Загружаем сохранённый черновик…</p>
</template>
