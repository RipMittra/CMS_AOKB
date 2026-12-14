import { computed, ref, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { VIEWPORTS } from '../../../shared/blockStyles.js'
import { findBlock } from '../../../shared/blocks/tree.js'

export function useBuilderPreview({ blocks, selectedId, catalogView, onSelectBlock, openBlockPalette }) {
  const scaleMode = ref('fit')
  const canvasHost = ref(null)
  const canvasWidth = ref(800)
  const previewScale = computed(() => scaleMode.value === 'actual' ? 1 : Math.min(1, canvasWidth.value / VIEWPORTS[deviceMode.value]))
  let resizeObserver
  onMounted(async () => {
   await nextTick()
   if (canvasHost.value) { resizeObserver = new ResizeObserver(entries => { canvasWidth.value = entries[0].contentRect.width }); resizeObserver.observe(canvasHost.value) }
  })
  onUnmounted(() => resizeObserver?.disconnect())
  const deviceMode = ref('desktop')
  const cleanPreview = ref(false)
  const previewFrame = ref(null)
  const previewUrl = '/builder-preview'
  const visibleBlocks = computed(() => blocks.value.filter(block => !block.hidden))
  const previewWidth = computed(() => `${VIEWPORTS[deviceMode.value]}px`)

  function sendPreviewState() {
    const frame = previewFrame.value?.contentWindow
    if (!frame) return
    frame.postMessage({
      channel: 'aokb-builder-preview', type: 'state',
      blocks: JSON.parse(JSON.stringify(visibleBlocks.value)),
      selectedId: selectedId.value,
      catalogView: catalogView.value ? {...catalogView.value} : null,
      cleanPreview: cleanPreview.value,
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

  watch([visibleBlocks, selectedId, cleanPreview, catalogView], sendPreviewState, { deep: true, flush: 'post' })
  onMounted(() => window.addEventListener('message', onPreviewMessage))
  onUnmounted(() => window.removeEventListener('message', onPreviewMessage))

  return { scaleMode, canvasHost, previewScale, deviceMode, cleanPreview, previewFrame, previewUrl, previewWidth, sendPreviewState, scrollToSelectedBlock }
}
