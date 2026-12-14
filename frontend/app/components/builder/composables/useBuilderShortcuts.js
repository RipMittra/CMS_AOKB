import { onMounted, onUnmounted } from 'vue'

export function useBuilderShortcuts({ editing, cleanPreview, page, canUndo, canRedo, restoreHistory, openBlockPalette }) {
  function onHistoryKeydown(event) {
    if (!editing.value || cleanPreview.value) return
    if (!(event.ctrlKey || event.metaKey) || event.altKey) return
    const target = event.target
    if (target?.closest?.('input, textarea, select, [contenteditable="true"]')) return
    if (event.key.toLowerCase() !== 'z' && event.key.toLowerCase() !== 'y') return
    const redo = event.key.toLowerCase() === 'y' || event.shiftKey
    if (redo ? !canRedo.value : !canUndo.value) return
    event.preventDefault()
    restoreHistory(redo ? 1 : -1)
  }

  function onPaletteKeydown(event) {
    if (!editing.value) return
    if (event.defaultPrevented || event.key !== '/'
      || event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return
    if (cleanPreview.value || !page.value) return
    if (event.target?.closest?.('input, textarea, select, [contenteditable], [role="dialog"]')) return
    event.preventDefault()
    openBlockPalette()
  }

  onMounted(() => window.addEventListener('keydown', onHistoryKeydown))
  onUnmounted(() => window.removeEventListener('keydown', onHistoryKeydown))
  onMounted(() => window.addEventListener('keydown', onPaletteKeydown))
  onUnmounted(() => window.removeEventListener('keydown', onPaletteKeydown))

  return { onHistoryKeydown, onPaletteKeydown }
}
