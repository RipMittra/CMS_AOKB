<script setup>
import { nextTick, onMounted, onUnmounted, ref, watch, provide } from 'vue'
import PageRenderer from '~/components/rendering/PageRenderer.vue'
import SiteShell from '~/components/site/SiteShell.vue'

const previewEmployeeId = ref('')
provide('previewEmployeeId', previewEmployeeId)
const blocks = ref([])
const previewBlocks = useNewsPreviewBlocks(blocks)
const selectedId = ref(null)
const catalogView = ref(null)
const contactsPage = ref(false)
provide('isContactsPage', contactsPage)
const sectionPage = ref(false)
const cleanPreview = ref(false)
const frameOrigin = window.location.origin
const channel = 'aokb-builder-preview'

function send(type, data = {}) {
  if (window.parent === window) return
  window.parent.postMessage({ channel, type, ...data }, frameOrigin)
}
function onMessage(event) {
  if (event.origin !== frameOrigin || event.source !== window.parent) return
  const data = event.data
  if (data?.channel !== channel) return
  if (data.type === 'state' && Array.isArray(data.blocks)) {
    blocks.value = data.blocks
    previewEmployeeId.value = data.previewEmployeeId || ''
    selectedId.value = data.selectedId
    catalogView.value = data.catalogView ?? null
    contactsPage.value = data.contactsPage === true
    sectionPage.value = data.sectionPage === true
    cleanPreview.value = data.cleanPreview === true
  }
  if (data.type === 'scroll-to') {
    nextTick(() => {
      const element = [...document.querySelectorAll('[data-render-block]')]
        .find(el => el.dataset.renderBlock === data.id)
      element?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    })
  }
}
function chooseBlock(event) {
  const id = event.target.closest?.('[data-render-block]')?.dataset.renderBlock
  if (!id) return
  if (cleanPreview.value) return
  event.preventDefault()
  send('select', { id })
}
function blockInteraction(event) {
  if (cleanPreview.value) return
  if (event.target.closest('a, button, input, textarea, select, form, [contenteditable]')) {
    event.preventDefault()
  }
}
function openParentPalette(event) {
  if (cleanPreview.value || event.defaultPrevented || event.key !== '/' || event.ctrlKey
    || event.metaKey || event.altKey || event.isComposing || window.parent === window) return
  if (event.target?.closest?.('input, textarea, select, [contenteditable]')) return
  event.preventDefault()
  send('open-palette')
}

onMounted(() => {
  window.addEventListener('message', onMessage)
  window.addEventListener('keydown', openParentPalette)
  send('ready')
})
onUnmounted(() => {
  window.removeEventListener('message', onMessage)
  window.removeEventListener('keydown', openParentPalette)
})
</script>

<template>
  <div class="frame-preview" @click.capture="blockInteraction" @click="chooseBlock" @submit.capture.prevent>
    <SiteShell :class="{ 'public-site': sectionPage }">
    <p v-if="!blocks.length" class="frame-empty">Добавьте первый блок в библиотеке или структуре страницы.</p>
      <PageRenderer :blocks="previewBlocks" :editor-mode="!cleanPreview" :selected-id="selectedId" :catalog-view="catalogView" />
    </SiteShell>
  </div>
</template>
<style scoped>.frame-preview{min-height:100vh;background:white}.frame-empty{padding:48px 24px;color:#697482;text-align:center}</style>
