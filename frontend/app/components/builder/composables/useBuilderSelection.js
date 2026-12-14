import { computed, ref, shallowRef, watch } from 'vue'
import { findBlock } from '../../../shared/blocks/tree.js'
import { blockPath } from '../../../shared/editorDesign.js'

// Editor-local selection. The document and history remain in the existing controller.
export function useBuilderSelection({ blocks, currentPageId, storageReady, travelHistory }) {
  const selectedId = ref(blocks.value[0]?.id ?? null)
  const catalogView = ref(null)
  const activeTextField = shallowRef(null)
  const selectedBlock = computed(() => findBlock(blocks.value, selectedId.value) ?? null)
  const selectionPath = computed(() => blockPath(blocks.value, selectedId.value))
  const lockSource = computed(() => selectionPath.value.find(({ id }) => findBlock(blocks.value, id)?.locked))
  const selectionLocked = computed(() => Boolean(lockSource.value))

  function selectBlock(id) {
    catalogView.value = null
    activeTextField.value = null
    selectedId.value = id
  }
  function clearMissingSelection() {
    if (!findBlock(blocks.value, selectedId.value)) selectedId.value = null
  }
  function canMoveSelected(direction) {
    if (selectionLocked.value) return false
    const parent = selectionPath.value.at(-2)
    const siblings = parent ? findBlock(blocks.value, parent.id)?.children : blocks.value
    const index = siblings?.findIndex(block => block.id === selectedId.value) ?? -1
    const neighbor = index < 0 ? null : siblings[index + direction]
    return Boolean(neighbor && !neighbor.locked)
  }
  function onSettingsFocus(event) {
    if (!activeTextField.value?.contains(event.target)) activeTextField.value = null
  }
  function restoreHistory(direction) {
    activeTextField.value = null
    travelHistory(direction)
    clearMissingSelection()
  }
  // Retain the existing first-block policy when changing pages or restoring storage.
  watch([currentPageId, storageReady], () => {
    catalogView.value = null
    selectedId.value = blocks.value[0]?.id ?? null
  })
  watch([selectedId, currentPageId, selectionLocked], () => { activeTextField.value = null })

  return {
    selectedId, selectedBlock, selectionPath, lockSource, selectionLocked,
    catalogView, activeTextField, selectBlock, clearMissingSelection,
    canMoveSelected, onSettingsFocus, restoreHistory,
  }
}
