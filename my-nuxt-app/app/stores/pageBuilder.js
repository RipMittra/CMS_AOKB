import { findBlock } from '../shared/blocks/tree.js'
import { createCompatibleBlock } from '../shared/blocks/catalog.js'
import { createDocumentController } from '../shared/documentController.js'
import { defineStore } from 'pinia'
import { ref, computed, watch, unref } from 'vue'
import { createCmsBackend } from './cmsBackend'
import { createId, normalizePagesHero, createBlockSettings } from './pageBuilderDefaults'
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
  const selectedBlockId = ref(null)
  function createBlock(info) {
    if (!info || typeof info.type !== 'string') throw new Error('Не указан тип блока')
    return createCompatibleBlock(info.type,createId('block'),createBlockSettings(info.type),info.title)
  }
  const commands = createDocumentController({ pages,currentPageId,createBlock,createId })
  const backend = createCmsBackend({ pages,currentPageId,flushLocal:() => localStorageActions.flush() })
  const blocks = computed({ get:() => currentPage.value?.blocks ?? [], set:next => commands.commit(next) })
  const selectedBlock = computed(() => findBlock(blocks.value,selectedBlockId.value))
  function selectPage(id) { if (pages.value.some(p => p.id === id)) currentPageId.value = id }
  function selectBlock(id) {
    if (id !== null && !findBlock(blocks.value,id)) throw new Error('Блок не найден')
    selectedBlockId.value = id
  }
  function addPage(title) {
    const clean = String(title ?? '').trim()
    if (!clean) return null
    const page = { id:createId('page'), title:clean, blocks:[] }
    pages.value.push(page); currentPageId.value = page.id
    return page
  }
  watch(currentPageId, () => { selectedBlockId.value = null }, { flush:'sync' })
  watch(blocks, () => { if (selectedBlockId.value && !findBlock(blocks.value,selectedBlockId.value)) selectedBlockId.value = null }, { flush:'sync' })
  const localStorageActions = setupPageBuilderStorage({ pages,currentPageId,selectPage,storageBlocked,
    storageReady,localSaveState,localRecoveryAvailable,onIssue:(message, blocked) => {
      storageError.value = message
      if (blocked) storageBlocked.value = true
    } })
  return {
    pages,currentPageId,currentPage,blocks,selectedBlockId,selectedBlock,selectPage,selectBlock,addPage,storageError,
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
