import { createBlockFromContract } from '../shared/blocks/factory.js'
import { createDocumentController } from '../shared/documentController.js'
import { defineStore } from 'pinia'
import { ref, computed, unref } from 'vue'
import { createCmsBackend } from './cmsBackend'
import { createId, normalizePagesHero } from './pageBuilderDefaults'
import { loadPages, loadCurrentPageId, setupPageBuilderStorage } from './pageBuilderStorage'

export const usePageBuilderStore = defineStore('pageBuilder', () => {
  const storageError = ref(''), storageBlocked = ref(false)
  const storageReady = ref(false)
  const localSaveState = ref({ status: 'loading', savedAt: null })
  const localRecoveryAvailable = ref(false)
  const pages = ref(loadPages((message, blocked) => { storageError.value = message; if (blocked) storageBlocked.value = true }))
  const currentPageId = ref(loadCurrentPageId(pages.value))
  if (!pages.value.some(p => p.id === currentPageId.value)) currentPageId.value = pages.value[0]?.id ?? null
  const currentPage = computed(() => pages.value.find(p => p.id === currentPageId.value) ?? null)
  function createBlock(info) {
    if (!info || typeof info.type !== 'string') throw new Error('Не указан тип блока')
    return createBlockFromContract(info.type,createId('block'),{ title: info.title })
  }
  const commands = createDocumentController({ pages,currentPageId,createBlock,createId })
  const backend = createCmsBackend({ pages,currentPageId,flushLocal:() => localStorageActions.flush() })
  const blocks = computed({ get:() => currentPage.value?.blocks ?? [], set:next => commands.commit(next) })
  function selectPage(id) { if (pages.value.some(p => p.id === id)) currentPageId.value = id }
  function addPage(title) {
    const clean = String(title ?? '').trim()
    if (!clean) return null
    const page = { id:createId('page'), title:clean, blocks:[] }
    pages.value.push(page); currentPageId.value = page.id
    return page
  }
  const localStorageActions = setupPageBuilderStorage({ pages,currentPageId,selectPage,storageBlocked,
    storageReady,localSaveState,localRecoveryAvailable,onIssue:(message, blocked) => {
      storageError.value = message
      if (blocked) storageBlocked.value = true
    } })
  return {
    pages,currentPageId,currentPage,blocks,selectPage,addPage,storageError,
    storageReady,localSaveState,saveLocalDraft:localStorageActions.flush,
    localRecoveryAvailable,recoverLocalDraft:() => localStorageActions.recover?.(),
    addBlock: info => commands.insert(info),
    addBlockToPage: (id,info) => commands.insert(info,null,undefined,String(unref(id))),
    insertNestedBlock: commands.insert,moveNestedBlock: commands.move,removeNestedBlock: commands.remove,
    replaceBlockTree: commands.commit,updateBlock: (block,id,group) => commands.update(block.id,() => block,id,false,group),
    duplicateBlock: commands.duplicate,reorderBlock: commands.reorder,
    toggleVisibility: (id,pageId) => commands.update(id,node => ({ ...node,hidden:!node.hidden }),pageId),
    toggleLock: (id,pageId) => commands.update(id,node => ({ ...node,locked:!node.locked }),pageId,true),
    restoreHistory: commands.travel,canUndo:commands.canUndo,canRedo:commands.canRedo,
    ...backend,
    async loadPagesFromBackend() {
      await localStorageActions.ready
      if (storageBlocked.value) return false
      return backend.loadPagesFromBackend()
    },
  }
})
