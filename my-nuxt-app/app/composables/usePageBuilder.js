import { computed, unref} from 'vue'
import { storeToRefs } from 'pinia'
import { usePageBuilderStore } from '../stores/pageBuilder'
import { cmsFingerprint } from '../stores/cmsBackend.js'

export function usePageBuilder(pageId) {
  const store = usePageBuilderStore()

  const {
    pages,
    currentPageId,
    currentPage,
    saveStates,
    loadError,
    storageError,
    storageReady,
    localSaveState,
    localRecoveryAvailable,
  } = storeToRefs(store)

  const resolvedPageId = computed(() =>
    String(unref(pageId ?? currentPageId) ?? 'home'),
  )

  const page = computed(
    () =>
      pages.value.find(
        (item) => item.id === resolvedPageId.value,
      ) ?? null,
  )

  const blocks = computed({
    get() {
      return storageReady.value ? page.value?.blocks ?? [] : []
    },

    set(value) {
      if (page.value) {
        store.replaceBlockTree(value, resolvedPageId.value)
      }
    },
  })

  function addBlock(blockInfo) {
    return store.addBlockToPage(
      resolvedPageId.value,
      blockInfo,
    )
  }

  return {
    insertBlock: (info,parentId,index) => store.insertNestedBlock(info,parentId,index,resolvedPageId.value),
    appendPreset: newBlocks => store.replaceBlockTree([...blocks.value,...newBlocks],resolvedPageId.value),
    storageError,
    storageReady,
    localSaveState,
    saveLocalDraft: store.saveLocalDraft,
    localRecoveryAvailable,
    recoverLocalDraft: store.recoverLocalDraft,
    moveBlock: (id,parentId,index) => store.moveNestedBlock(id,parentId,index,resolvedPageId.value),
    updateBlock: (block,group) => store.updateBlock(block,resolvedPageId.value,group),
    duplicateBlock: id => store.duplicateBlock(id,resolvedPageId.value),
    removeBlock: id => store.removeNestedBlock(id,resolvedPageId.value),
    reorderBlock: (id,direction) => store.reorderBlock(id,direction,resolvedPageId.value),
    toggleVisibility: id => store.toggleVisibility(id,resolvedPageId.value),
    toggleLock: id => store.toggleLock(id,resolvedPageId.value),
    restoreHistory: direction => store.restoreHistory(direction,resolvedPageId.value),
    canUndo: computed(() => resolvedPageId.value === currentPageId.value && store.canUndo),
    canRedo: computed(() => resolvedPageId.value === currentPageId.value && store.canRedo),
    loadError,
    saveState: computed(() => saveStates.value[resolvedPageId.value] ?? { status: 'idle', error: '' }),
    isDirty: computed(() => !!page.value && cmsFingerprint(page.value) !== page.value.cmsBaseline),
    savePage: () => store.savePageToBackend(resolvedPageId.value),
    publishPage: () => store.publishPageInBackend(resolvedPageId.value),
    setHomePage: () => store.setHomePageInBackend(resolvedPageId.value),
    unpublishPage: () => store.unpublishPageInBackend(resolvedPageId.value),
    getServerDraft: () => store.getServerDraft(resolvedPageId.value),
    acceptServerDraft: () => store.acceptServerDraft(resolvedPageId.value),
    pages,
    page,
    blocks,
    currentPageId,
    currentPage,
    selectPage: store.selectPage,
    loadPagesFromBackend: store.loadPagesFromBackend,
    addPage: store.addPage,
    deletePage: store.deletePage,
    publishReviewedPage: store.publishReviewedPage,
    addBlock,
  }
}
