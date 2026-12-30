import { isContactsPage } from '../../../shared/contactDirectory.js'
import { computed, ref, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { VIEWPORTS } from '../../../shared/blockStyles.js'
import { findBlock } from '../../../shared/blocks/tree.js'

export function useBuilderPreview({ blocks, page, selectedId, catalogView, previewEmployeeId = ref(''), onSelectBlock, openBlockPalette }) {
  const scaleMode = ref('fit')
  const canvasHost = ref(null)
  const canvasWidth = ref(800)
  const canvasHeight = ref(800)
  const previewScale = computed(() => scaleMode.value === 'actual' ? 1 : Math.min(1, canvasWidth.value / VIEWPORTS[deviceMode.value]))
  const canvasToolbarHeight = ref(48)
  const previewHeight = computed(() => Math.max(240, Math.floor((canvasHeight.value - canvasToolbarHeight.value) / Math.max(previewScale.value, 0.01))))
  let resizeObserver
  let toolbarObserver
  onMounted(async () => {
    await nextTick()
    const host = canvasHost.value
    if (!host || typeof ResizeObserver === 'undefined') return
    resizeObserver = new ResizeObserver(entries => {
      const { width, height } = entries[0].contentRect
      // Hidden editor panels report zero dimensions. Keep the last usable viewport.
      if (width > 0) canvasWidth.value = width
      if (height > 0) canvasHeight.value = height
    })
    resizeObserver.observe(host)
    const toolbar = host.querySelector?.('.canvas-tools')
    if (toolbar) {
      toolbarObserver = new ResizeObserver(entries => {
        const { height } = entries[0].contentRect
        if (height > 0) canvasToolbarHeight.value = height + 16
      })
      toolbarObserver.observe(toolbar)
    }
  })
  onUnmounted(() => {
    resizeObserver?.disconnect()
    toolbarObserver?.disconnect()
  })
  const deviceMode = ref('desktop')
  const cleanPreview = ref(false)
  const previewFrame = ref(null)
  const previewUrl = '/builder-preview'
  const contactsPage = computed(() => isContactsPage(page?.value))
  const sectionPage = computed(() => Boolean(page?.value?.draftPath && page.value.draftPath !== '/'))
  const visibleBlocks = computed(() => blocks.value.filter(block => !block.hidden))
  const previewWidth = computed(() => `${VIEWPORTS[deviceMode.value]}px`)

  function sendPreviewState() {
    const frame = previewFrame.value?.contentWindow
    if (!frame) return
    frame.postMessage({
      channel: 'aokb-builder-preview', type: 'state',
      blocks: JSON.parse(JSON.stringify(visibleBlocks.value)),
      contactsPage: contactsPage.value,
      sectionPage: sectionPage.value,
      selectedId: selectedId.value,
      catalogView: catalogView.value ? {...catalogView.value} : null,
      cleanPreview: cleanPreview.value,
      previewEmployeeId: previewEmployeeId.value,
    }, window.location.origin)
  }
  function onPreviewMessage(event) {
    if (event.origin !== window.location.origin || event.source !== previewFrame.value?.contentWindow) return
    const data = event.data
    if (data?.channel !== 'aokb-builder-preview') return
    if (data.type === 'ready') sendPreviewState()
    if (data.type === 'open-palette') openBlockPalette()
    if (data.type === 'select' && Boolean(findBlock(visibleBlocks.value, data.id))) {
      onSelectBlock(data.id)
    }
  }
  function scrollToSelectedBlock() {
    previewFrame.value?.contentWindow?.postMessage({
      channel: 'aokb-builder-preview', type: 'scroll-to', id: selectedId.value,
    }, window.location.origin)
  }

  watch([visibleBlocks, contactsPage, sectionPage, selectedId, cleanPreview, catalogView, previewEmployeeId], sendPreviewState, { deep: true, flush: 'post' })
  onMounted(() => window.addEventListener('message', onPreviewMessage))
  onUnmounted(() => window.removeEventListener('message', onPreviewMessage))

  return { scaleMode, canvasHost, previewScale, deviceMode, cleanPreview, previewFrame, previewUrl, previewWidth, previewHeight, sendPreviewState, scrollToSelectedBlock }
}
