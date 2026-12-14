<script setup>
import { computed, ref, shallowRef, watch, onMounted, onUnmounted, provide, inject, nextTick } from 'vue'
import { RouterLink } from 'vue-router'
import BuilderTree from './tree/BuilderTree.vue'
import CatalogPublicationReadiness from './CatalogPublicationReadiness.vue'
import { findBlock, getMoveDestinations, validateBlockTree } from '../../shared/blocks/tree.js'

import BlockPalette from './BlockPalette.vue'
import BlockActions from './BlockActions.vue'
import BlockSettings from './settings/BlockSettings.vue'
import InsertBlockZone from './tree/InsertBlockZone.vue'
import { usePageBuilder } from '../../composables/usePageBuilder.js'
import { VIEWPORTS } from '../../shared/blockStyles.js'
import { blockPath } from '../../shared/editorDesign.js'
import { writeDocument, toEditorBlocks } from '../../shared/pageDocument.js'
import { LAYOUTS } from '../../shared/blocks/layouts.js'
import { catalogContext, catalogAllowedChildren, catalogLabels } from '../../shared/blocks/catalogEditor.js'
import { apiRequest } from '../../api/index.js'
import PageRenderer from '../rendering/PageRenderer.vue'
import { directoryRecord } from '../../shared/blocks/medicalDirectory.js'
import {createPresetBlocks} from '../../shared/pagePresets.js'
import { appendLegacyPages } from '../../shared/legacyPageImport.js'
import { openDraftDatabase, createDraftDatabase, unpackDraftMedia } from '../../shared/localDraftDatabase.js'

const {
  pages,
  page,
  blocks,
  currentPageId,
  loadPagesFromBackend,
  loadError,
  storageError,
  storageReady,
  localSaveState,
  saveLocalDraft,
  localRecoveryAvailable,
  recoverLocalDraft,
  saveState,
  isDirty,
  savePage,
  publishPage, unpublishPage, getServerDraft, acceptServerDraft, setHomePage, appendPreset,
  selectPage,
  addPage,
  deletePage,
  publishReviewedPage,
  updateBlock: updateDocumentBlock,
  duplicateBlock: duplicateDocumentBlock,
  removeBlock: removeDocumentBlock,
  reorderBlock, toggleVisibility: toggleDocumentVisibility, toggleLock: toggleDocumentLock,
  canUndo, canRedo, restoreHistory: travelHistory,
  insertBlock,
  moveBlock: moveToParent,
} = usePageBuilder()

const structureError = ref('')
const editing = ref(false)
const pageSearch = ref('')
const listingReady = ref(false)
const reviewDialog = ref(null)
const reviewed = ref(null)
const reviewBusy = ref(false)
const reviewError = ref('')
const reviewPageId = ref(null)
const publishedReview = ref(null)
async function publishReview() {
  reviewBusy.value = true
  reviewError.value = ''
  try {
    const result = await publishReviewedPage(reviewPageId.value, reviewed.value)
    publishedReview.value = result.publication
    deletionMessage.value = 'Страница «' + result.draft.title + '» опубликована.'
  } catch (error) { reviewError.value = error.message }
  finally { reviewBusy.value = false }
}
async function refreshReview() {
  reviewBusy.value = true
  reviewError.value = ''
  try { reviewed.value = await getServerDraft() }
  catch (error) { reviewError.value = error.message }
  finally { reviewBusy.value = false }
}
async function reviewPage(item) {
  selectPage(item.id)
  reviewPageId.value = item.id
  publishedReview.value = null
  reviewed.value = null
  reviewError.value = ''
  reviewBusy.value = true
  reviewDialog.value.showModal()
  try { reviewed.value = await getServerDraft() }
  catch (error) { reviewError.value = error.message }
  finally { reviewBusy.value = false }
}

const propertiesDialog = ref(null)
const form = ref({})
const propertyTarget = ref(null)
const savingProperties = ref(false)
const propertyError = ref('')
function openProperties(item) {
  searchSettings.value = false
  selectPage(item.id)
  propertyTarget.value = item.id
  form.value = { title:item.title, parent:item.parent ?? null, slug:item.slug || '',
    seoTitle:item.seoTitle || '', seoDescription:item.seoDescription || '' }
  propertyError.value = ''
  propertiesDialog.value.showModal()
}
async function saveProperties() {
  if (savingProperties.value) return
  const target = page.value
  if (!target || target.id !== propertyTarget.value || target.cmsPending || target.cmsConflict) {
    propertyError.value = 'Откройте страницу в редакторе и проверьте состояние черновика.'
    return
  }
  savingProperties.value = true
  try {
    Object.assign(target, form.value)
    await savePage()
    deletionMessage.value = 'Черновик страницы «' + target.title + '» сохранён.'
    propertiesDialog.value.close()
  } catch (error) { propertyError.value = error.message }
  finally { savingProperties.value = false }
}
async function managePage(item, action) {
  selectPage(item.id)
  deleting.value = true
  try {
    if (action === 'home') await assignHome()
    else if (window.confirm('Снять страницу «' + item.title + '» с публикации?')) await pageAction(unpublishPage)
    deletionMessage.value = structureError.value
  } finally { deleting.value = false }
}
const deleting = ref(false)
const deletionMessage = ref('')
async function confirmDeletion(item) {
  if (deleting.value || !window.confirm('Удалить страницу «' + item.title + '» ' +
      (item.backendId ? 'из CMS и с этого устройства' : 'с этого устройства') + '? Отменить удаление нельзя.')) return
  deleting.value = true
  try {
    await deletePage(item.id)
    deletionMessage.value = 'Страница «' + item.title + '» удалена.'
  } catch (error) { deletionMessage.value = error.message }
  finally { deleting.value = false }
}
const filteredPages = computed(() => pages.value.filter(item =>
  item.title.toLocaleLowerCase().includes(pageSearch.value.trim().toLocaleLowerCase())
))
const listPage = ref(1)
const pageCount = computed(() => Math.max(1, Math.ceil(filteredPages.value.length / 6)))
const visiblePages = computed(() => filteredPages.value.slice((listPage.value-1)*6,listPage.value*6))
watch(pageSearch, () => { listPage.value = 1 })
watch(pageCount, count => { listPage.value = Math.min(listPage.value,count) })
const searchSettings = ref(false)
function openPage(item) {
  selectPage(item.id)
  editing.value = true
}
provide('siteContactsEditor', { blocks, page })
function addPreset(id){
  if(!page.value){structureError.value='Сначала создайте или выберите страницу.';return}
  try{
    const added = createPresetBlocks(id,undefined,blocks.value)
    appendPreset(added)
    if(id === 'centersDirectory') {
      selectFromTree(added.find(row => row.type === 'catalog').id)
      propertiesVisible.value = true
      structureError.value = ''
    } else structureError.value='Набор добавлен в конец страницы. Его можно отменить. Заполните подсказки перед публикацией.'
  }
  catch(error){structureError.value=error.message}
}
const parentChoices = ref([]), serverPreview = ref(null), serverDialog = ref(null)
async function pageAction(action) {
  structureError.value = ''
  try { await action() } catch (error) { structureError.value = error.message }
}
async function assignHome() {
  if (!window.confirm('Опубликовать эту страницу как главную по адресу /? Прежняя главная, если она есть, получит адрес по своему текущему slug. При изменении адресов опубликованных потомков операция будет отклонена.')) return
  await pageAction(setHomePage)
}
async function openServerPreview() {
  await pageAction(async () => { serverPreview.value = await getServerDraft(); await nextTick(); serverDialog.value.showModal() })
}
async function useServerVersion() {
  if (!window.confirm('Текущая локальная версия будет экспортирована в JSON, затем заменена серверной. Продолжить?')) return
  exportPage()
  await pageAction(acceptServerDraft)
  serverDialog.value.close()
}
async function importLegacyDrafts() {
  if (!window.confirm('Скопировать прежние общие черновики в текущую учётную запись? Исходные документы сохранятся.')) return
  await pageAction(async () => {
    const db = createDraftDatabase(await openDraftDatabase(globalThis.indexedDB,'aokb-builder-drafts'))
    let old
    try {
      const stored = await db.read()
      old = stored.current ? unpackDraftMedia(stored.current.pages,stored.assets) : JSON.parse(localStorage.getItem('aokb-pages-v1') || '[]')
    } finally { db.close() }
    const imported=await appendLegacyPages(pages.value,old)
    if (await saveLocalDraft() !== true) throw new Error('Не удалось сохранить импортированные черновики локально.')
    structureError.value = `Добавлено черновиков: ${imported}. Уже импортированные и полностью совпадающие пропущены.`
  })
}
provide('builderCommands', {
  allowed(parentId) { return catalogAllowedChildren(blocks.value,parentId) },
  insert(type, parentId, index) {
    try {
      if (parentId && !catalogAllowedChildren(blocks.value,parentId)?.includes(type)) throw new Error('Этот блок недоступен в выбранной области.')
      selectedId.value = insertBlock({ type }, parentId, index).id
      structureError.value = ''
    } catch (error) { structureError.value = error.message }
  },
  move(id, parentId, index) {
    try { moveToParent(id, parentId, index); structureError.value = '' }
    catch (error) { structureError.value = error.message }
  },
})

async function saveCurrentPage() {
  activeTextField.value = null
  try { await savePage() } catch { /* The persistent error is displayed below the toolbar. */ }
}

const saveLabel = computed(() => {
  if (!page.value) return 'Страница не выбрана'
  if (saveState.value.status === 'saving') return 'Сохранение на сервере…'
  if (saveState.value.status === 'error') return 'Ошибка сохранения на сервере'
  if (saveState.value.status === 'conflict') return 'Конфликт версий — сравните с сервером'
  if (saveState.value.status === 'verifying') return 'Результат запроса неизвестен — требуется проверка'
  return isDirty.value ? 'Есть изменения для отправки на сервер' : 'Сохранено на сервере'
})

onMounted(async () => {
  await loadPagesFromBackend()
  listingReady.value = true
  try { parentChoices.value = await apiRequest('/cms/allowed-parents/') } catch {}
})

const localSaveLabel = computed(() => ({
  loading: 'Загрузка локального черновика…',
  pending: 'Локальные изменения ожидают сохранения',
  saving: 'Сохранение в браузере…',
  saved: 'Черновик сохранён в браузере',
  error: 'Ошибка локального хранения',
  fallback: 'Черновик хранится в localStorage — объём ограничен',
}[localSaveState.value.status]))

const selectedId = ref(blocks.value[0]?.id ?? null)
const catalogView = ref(null)
const catalogSelection = computed(() => catalogContext(blocks.value,selectedId.value))
const catalogPaletteParent = computed(() => {
  const at = catalogSelection.value
  if (!at.catalog) return null
  const selected = at.path.at(-1)
  return LAYOUTS[selected?.type] ? selected.id : at.path.at(-2)?.id
})
provide('catalogEditor', {
  context:catalogSelection, view:catalogView, paletteParent:catalogPaletteParent,
  scope:currentPageId,
  getRecord:id => findBlock(blocks.value,id),
  importFromDirectory(catalogId,record) {
    const target = findBlock(blocks.value,catalogId)
    if (!['catalog','catalogEntry'].includes(target?.type)) throw new Error('Место добавления не найдено.')
    if (target.type === 'catalogEntry' && (record.kind !== 'department' || record.center_id !== target.settings?.directoryId)) throw new Error('Это отделение относится к другому центру.')
    if (target.children?.some(row => row.settings?.directoryId === record.id)) throw new Error('Этот центр уже добавлен в каталог.')
    const imported = directoryRecord(record)
    updateDocumentBlock({...target,children:[...(target.children ?? []),imported]})
    selectFromTree(imported.id)
  },
  bindToDirectory(id,record,useSource = false) {
    const at = catalogContext(blocks.value,id), current = at.path.at(-1),parent = at.path.at(-2)
    if (!current || !parent) throw new Error('Запись не найдена.')
    const source = directoryRecord(record)
    if (source.type !== current.type) throw new Error('Тип записи не совпадает.')
    if (current.type === 'catalogDetail' && record.center_id !== at.entry?.settings?.directoryId) throw new Error('Сначала свяжите родительский центр. Отделение должно относиться к этому центру.')
    if (parent.children.some(row => row.id !== id && row.settings?.directoryId === record.id)) throw new Error('Эта общая запись уже представлена в списке.')
    const details = current.type === 'catalogEntry' ? (current.children ?? []).filter(row => row.type === 'catalogDetail') : []
    if (details.some(row => row.settings?.directoryId && !record.departments?.some(item => item.id === row.settings.directoryId))) throw new Error('В центре есть связанные отделения другого источника. Сначала сделайте их самостоятельными.')
    const settings = useSource ? {...current.settings,...source.settings} : {...current.settings,directoryId:record.id,directoryRevision:record.draft_revision}
    updateDocumentBlock({...current,settings,children:useSource ? [...source.children.filter(row => row.type !== 'catalogDetail'),...details] : current.children})
  },
  detachDirectory(id) {
    const current = findBlock(blocks.value,id)
    if (!current) throw new Error('Запись не найдена.')
    const detach = row => {
      const {directoryId,directoryRevision,directoryPublishedRevision,...settings} = row.settings ?? {}
      return {...row,settings,...(row.children ? {children:row.children.map(detach)} : {})}
    }
    updateDocumentBlock(detach(current))
  },
  applyPublishedDirectory(id, record, keepPageDescription = false) {
    const at = catalogContext(blocks.value,id), current = at.path.at(-1)
    if (!current || current.settings?.directoryId !== record.id || record.published_revision !== record.draft_revision) throw new Error('Связь или опубликованная версия изменилась.')
    const source = directoryRecord(record)
    if (source.type !== current.type || (current.type === 'catalogDetail' && record.center_id !== at.entry?.settings?.directoryId)) throw new Error('Запись относится к другому центру.')
    const details = current.type === 'catalogEntry' ? (current.children ?? []).filter(row => row.type === 'catalogDetail') : []
    updateDocumentBlock({...current,settings:{...current.settings,...source.settings,directoryPublishedRevision:record.published_revision,keepPageDescription},children:keepPageDescription ? current.children : [...source.children.filter(row => row.type !== 'catalogDetail'),...details]})
  },
  refreshFromDirectory(id,record) {
    const current = findBlock(blocks.value,id)
    if (!current || current.settings?.directoryId !== record.id) throw new Error('Связь записи изменилась.')
    const replacement = directoryRecord(record)
    if (replacement.type !== current.type) throw new Error('Тип записи не совпадает.')
    const details = current.type === 'catalogEntry' ? (current.children ?? []).filter(row => row.type === 'catalogDetail') : []
    updateDocumentBlock({...current,settings:{...current.settings,...replacement.settings},children:[...replacement.children.filter(row => row.type !== 'catalogDetail'),...details]})
  },
  directorySaved(id,record) {
    const current = findBlock(blocks.value,id)
    if (!current || current.settings?.directoryId !== record.id) throw new Error('Связь записи изменилась.')
    if (record.kind !== (current.type === 'catalogEntry' ? 'center' : 'department')) throw new Error('Тип записи справочника не совпадает.')
    updateDocumentBlock({...current,settings:{...current.settings,directoryRevision:record.draft_revision}})
  },
  catalogFor:id => catalogContext(blocks.value,id).catalog,
  allowed:parentId => catalogAllowedChildren(blocks.value,parentId),
  open(id,tab = 'description') {
    selectFromTree(id)
    const at = catalogContext(blocks.value,id)
    catalogView.value = {catalog:at.catalog?.id,entry:at.entry?.id,detail:at.detail?.id,tab:at.detail ? 'items' : tab}
    propertiesVisible.value = true
  },
  insert(type,parentId) {
    const result = runCommand(() => {
      if (!catalogAllowedChildren(blocks.value,parentId)?.includes(type)) throw new Error('Этот блок недоступен в выбранной области.')
      const labels = catalogLabels(catalogContext(blocks.value,parentId).catalog)
      const recordTitle = type === 'catalogEntry' ? (labels.entry === 'центр' ? 'Новый центр' : 'Новая запись')
        : type === 'catalogDetail' ? (labels.detail === 'отделение' ? 'Новое отделение' : 'Новая вложенная запись') : undefined
      return insertBlock({type,recordTitle},parentId)
    })
    if (result) selectFromTree(result.id)
  },
  rename(id,title) {
    runCommand(() => {
      const node = findBlock(blocks.value,id)
      if (!node || !['catalogEntry','catalogDetail'].includes(node.type) || typeof title !== 'string' || !title.trim() || title.length > 300) throw new Error('Введите название длиной от 1 до 300 символов.')
      return updateDocumentBlock({...node,settings:{...node.settings,title:title.trim()}})
    })
  },
  duplicate: id => duplicateBlock(id),
  remove(id) {
    const parentId = catalogContext(blocks.value,id).path.at(-2)?.id
    removeBlock(id)
    if (!findBlock(blocks.value,id) && parentId) selectFromTree(parentId)
  },
  reorder(id,direction) {
    runCommand(() => {
      if (![1,-1].includes(direction)) throw new Error('Недопустимое направление.')
      const at = catalogContext(blocks.value,id),node = at.path.at(-1),parent = at.path.at(-2)
      if (!node || !parent || !['catalogEntry','catalogDetail'].includes(node.type)) throw new Error('Запись не найдена.')
      const records = parent.children.filter(row => row.type === node.type)
      const neighbor = records[records.findIndex(row => row.id === id)+direction]
      if (!neighbor) return
      if (neighbor.locked) throw new Error('Соседняя запись заблокирована.')
      return moveToParent(id,parent.id,parent.children.findIndex(row => row.id === neighbor.id))
    })
  },
})
const navigatorView = ref('structure')
const navigatorVisible = ref(true)
const propertiesVisible = ref(true)
const showSplitNavigator = ref(false)
let splitNavigatorMedia = null
const updateSplitNavigator = event => { showSplitNavigator.value = event.matches }
onMounted(() => {
  splitNavigatorMedia = window.matchMedia('(min-width: 1600px)')
  updateSplitNavigator(splitNavigatorMedia)
  splitNavigatorMedia.addEventListener('change', updateSplitNavigator)
})
onUnmounted(() => splitNavigatorMedia?.removeEventListener('change', updateSplitNavigator))
const canvasExpanded = ref(false)
const showNavigator = computed(() => navigatorVisible.value && !canvasExpanded.value && !cleanPreview.value)
const showProperties = computed(() => propertiesVisible.value && !canvasExpanded.value && !cleanPreview.value)
const showStructure = computed(() => showNavigator.value && navigatorView.value === 'structure')
const extraActions = ref(null)
const importInput = ref(null)
const blockSettings = ref(null)
const canvasInsert = ref(null)
const textToolbarTarget = shallowRef(null)
const activeTextField = shallowRef(null)
provide('builderTextToolbar', { target: textToolbarTarget, active: activeTextField })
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
    activeTextField.value = null
    catalogView.value = null
    selectedId.value = data.id
  }
}
function scrollToSelectedBlock() {
  previewFrame.value?.contentWindow?.postMessage({
    channel: 'aokb-builder-preview', type: 'scroll-to', id: selectedId.value,
  }, window.location.origin)
}
function selectFromTree(id) {
  catalogView.value = null
  activeTextField.value = null
  selectedId.value = id
  scrollToSelectedBlock()
}
const pageSectionRequest = inject('cmsPageSectionRequest', ref(null))
function findSectionBlock(nodes, type) {
  for (const node of nodes) {
    if (node.type === type) return node
    const nested = findSectionBlock(node.children ?? [], type)
    if (nested) return nested
  }
  return null
}
watch([pageSectionRequest, listingReady, storageReady], async ([request, ready, storage]) => {
  if (!request || !ready || !storage) return
  const item = pages.value.find(row => row.draftPath === request.path)
  pageSectionRequest.value = null
  if (!item) {
    structureError.value = 'Страница раздела недоступна для редактирования.'
    return
  }
  openPage(item)
  cleanPreview.value = false
  await nextTick()
  const block = request.types.map(type => findSectionBlock(blocks.value, type)).find(Boolean)
  structureError.value = ''
  canvasExpanded.value = false
  propertiesVisible.value = true
  if (block) {
    selectFromTree(block.id)
    notice.value = `«${request.title}». Сохраните изменения в черновике. На сайте они появятся после публикации страницы.`
  } else {
    navigatorVisible.value = true
    notice.value = `«${request.title}». Выберите нужный блок страницы в списке слева. Изменения появятся на сайте после публикации страницы.`
  }
}, { immediate: true })
watch([visibleBlocks, selectedId, cleanPreview, catalogView], sendPreviewState, { deep: true, flush: 'post' })
onMounted(() => window.addEventListener('message', onPreviewMessage))
onUnmounted(() => window.removeEventListener('message', onPreviewMessage))

const selectedBlock = computed(
  () =>
    findBlock(blocks.value, selectedId.value) ?? null,
)
const selectionPath = computed(() => blockPath(blocks.value, selectedId.value))
const lockSource = computed(() => selectionPath.value.find(({ id }) => findBlock(blocks.value, id)?.locked))
const selectionLocked = computed(() => Boolean(lockSource.value))
const showCanvasEdit = computed(() => Boolean(selectedBlock.value) && !showProperties.value)
const showCanvasActions = computed(() => Boolean(selectedBlock.value) && !showStructure.value &&
  (!lockSource.value || lockSource.value.id === selectedId.value))
function canMoveSelected(direction) {
  if (selectionLocked.value) return false
  const parent = selectionPath.value.at(-2)
  const siblings = parent ? findBlock(blocks.value, parent.id)?.children : blocks.value
  const index = siblings?.findIndex(block => block.id === selectedId.value) ?? -1
  const neighbor = index < 0 ? null : siblings[index + direction]
  return Boolean(neighbor && !neighbor.locked)
}
watch([selectedId, currentPageId, showProperties, selectionLocked], () => {
  activeTextField.value = null
})

function onSettingsFocus(event) {
  if (!activeTextField.value?.contains(event.target)) activeTextField.value = null
}

async function editSelectedBlock(action) {
  canvasExpanded.value = false
  propertiesVisible.value = true
  await nextTick()
  await blockSettings.value?.openContent(action)
}

// При переключении страницы выбираем первый блок новой страницы.
watch([currentPageId, storageReady], () => {
  catalogView.value = null
  selectedId.value = blocks.value[0]?.id ?? null
})

function restoreHistory(direction) {
  activeTextField.value = null
  travelHistory(direction)
  if (!findBlock(blocks.value,selectedId.value)) selectedId.value = null
}
function runCommand(action) {
  try { const result = action(); structureError.value = ''; return result }
  catch (error) { structureError.value = error.message }
}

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

function openBlockPalette() {
  if (!storageReady.value || cleanPreview.value || !page.value) return
  activeTextField.value = null
  canvasInsert.value?.openMenu()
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



const newPageOpen = ref(false)
const newPageTitle = ref('')
const notice = ref('')
const pendingImport = ref(null)
function createPage() { newPageOpen.value = true }
function submitNewPage() {
  const created = addPage(newPageTitle.value)
  if (!created) return
  editing.value = true
  selectedId.value = null
  newPageOpen.value = false
  newPageTitle.value = ''
  notice.value = 'Новая страница создана'
}
function confirmImport() {
  if (!pendingImport.value || pendingImport.value.pageId !== currentPageId.value) {
    pendingImport.value = null
    structureError.value = 'Выбранная страница изменилась. Выберите файл повторно.'
    return
  }
  runCommand(() => { blocks.value = pendingImport.value.blocks })
  if (!structureError.value) { selectedId.value = null; notice.value = 'Страница импортирована. Изменение можно отменить.' }
  pendingImport.value = null
}
watch(currentPageId, () => { pendingImport.value = null })

function addBlock(blockInfo) {
  const block = runCommand(() => {
    const parentId = catalogPaletteParent.value
    if (parentId && !catalogAllowedChildren(blocks.value,parentId)?.includes(blockInfo.type)) throw new Error('Этот блок недоступен в выбранной области.')
    return insertBlock(blockInfo,parentId)
  })
  if (block) selectedId.value = block.id
}

function updateBlock(block, group) { runCommand(() => updateDocumentBlock(block, group)) }
function moveBlockById(id,direction) { runCommand(() => reorderBlock(id,direction)) }

const moveDialog = ref(null)
const movingBlockId = ref(null)
const destination = ref('')
const moveTargets = computed(() => getMoveDestinations(blocks.value, movingBlockId.value))
const movingBlockTitle = computed(() => blockPath(blocks.value, movingBlockId.value).at(-1)?.title)

async function openBlockMoveDialog(id) {
  movingBlockId.value = id
  destination.value = ''
  structureError.value = ''
  await nextTick()
  moveDialog.value?.showModal()
}
provide('openBlockMoveDialog', openBlockMoveDialog)

async function confirmBlockMove() {
  const target = moveTargets.value.find(item => JSON.stringify(item.parentId) === destination.value)
  if (!target) return
  const id = movingBlockId.value
  runCommand(() => moveToParent(id, target.parentId))
  if (structureError.value) return
  moveDialog.value.close()
  selectedId.value = id
  notice.value = 'Блок перемещён. Действие можно отменить.'
  await nextTick()
  scrollToSelectedBlock()
}
function duplicateBlock(id) {
  const copy = runCommand(() => duplicateDocumentBlock(id))
  if (copy) selectedId.value = copy.id
}
function removeBlock(id) {
  runCommand(() => removeDocumentBlock(id))
  if (!findBlock(blocks.value,selectedId.value)) selectedId.value = null
}
function toggleVisibility(id) { runCommand(() => toggleDocumentVisibility(id)) }
function toggleLock(id) { runCommand(() => toggleDocumentLock(id)) }

function exportPage() {
  if (!page.value) {
    structureError.value = 'Сначала выберите страницу'
    return
  }

  const exportedPage = {
    ...writeDocument(blocks.value),
    id: page.value.id,
    title: page.value.title,
    slug: page.value.slug || page.value.id,
    parent: page.value.parent ?? null,
    seoTitle: page.value.seoTitle || '',
    seoDescription: page.value.seoDescription || '',
    exportedAt: new Date().toISOString(),
  }

  const blob = new Blob(
    [JSON.stringify(exportedPage, null, 2)],
    { type: 'application/json;charset=utf-8' },
  )

  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  const safeName =
    page.value.title
      .toLowerCase()
      .replace(/[^a-zа-яё0-9]+/gi, '-')
      .replace(/^-|-$/g, '') || 'page'

  link.href = url
  link.download = `${safeName}.json`

  document.body.appendChild(link)
  link.click()
  link.remove()

  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function importPage(event) {
  const input = event.target
  const file = input.files?.[0]

  if (!file) return

  const importPageId = currentPageId.value
  const reader = new FileReader()

  reader.onload = () => {
    try {
      const importedBlocks = toEditorBlocks(JSON.parse(reader.result))

      if (!page.value) {
        throw new Error('Текущая страница не найдена')
      }

      if (currentPageId.value !== importPageId) throw new Error('Страница изменилась во время чтения файла')
      pendingImport.value = { pageId:importPageId, blocks:importedBlocks }
    } catch (error) {
      structureError.value = `Ошибка импорта: ${error.message}`
    } finally {
      input.value = ''
    }
  }

  reader.onerror = () => {
    structureError.value = 'Не удалось прочитать файл'
    input.value = ''
  }

  reader.readAsText(file, 'UTF-8')
}
</script>

<template>
  <section v-if="!editing" class="cms-pages" :inert="deleting">
    
    <header><h1>Страницы сайта</h1>
      <button class="editor-button editor-button--primary" :disabled="!listingReady || !storageReady" @click="createPage">Добавить страницу</button>
    </header>
    <label>Поиск по названию <input v-model="pageSearch" type="search" /></label>
    <p v-if="loadError" role="alert">{{ loadError }}</p>
    <p v-if="storageError" role="alert">{{ storageError }}</p>
    <p v-if="!listingReady" role="status">Загружаем страницы…</p>
    <p v-else-if="!filteredPages.length">Страницы не найдены.</p>
    <ul v-else><li v-for="item in visiblePages" :key="item.id">
      <div><strong>{{ item.title }}</strong><small>{{ item.backendStore !== 'cms-v1' ? 'Черновик на этом устройстве' : item.publication?.is_active ? 'Есть опубликованная версия' : 'Без публикации' }}</small></div>
      <button class="editor-button" :disabled="!storageReady" @click="openPage(item)">Редактировать</button>
      <button class="editor-button" :disabled="!storageReady || !!item.cmsPending || saveState.status === 'saving'" @click="openProperties(item)">Свойства</button>
      <details name="page-actions" @focusout="!$event.currentTarget.contains($event.relatedTarget) && ($event.currentTarget.open = false)"><summary class="editor-button">Ещё</summary><div class="page-menu" @click="$event.currentTarget.parentElement.open = false">
        <button v-if="item.backendStore === 'cms-v1'" :disabled="!!item.cmsPending" @click="reviewPage(item)">Предпросмотр черновика</button>
        <button v-if="item.permissions?.can_unpublish && item.publication?.is_active" class="editor-button" :disabled="!!item.cmsPending" @click="managePage(item,'unpublish')">Снять с публикации</button>
        <button v-if="item.permissions?.can_set_home && !item.parent" class="editor-button" :disabled="!!item.cmsPending" @click="managePage(item,'home')">Назначить главной и опубликовать</button>
      <button v-if="!item.backendId || item.permissions?.can_delete" class="editor-button delete-action"
        :disabled="!storageReady || !!item.cmsPending" @click="confirmDeletion(item)">Удалить</button>
      </div></details>
    </li></ul>
    <footer><span role="status">{{ deletionMessage }}</span>
      <nav v-if="pageCount > 1" aria-label="Страницы списка"><button :disabled="listPage === 1" @click="listPage--">Назад</button> {{ listPage }} / {{ pageCount }} <button :disabled="listPage === pageCount" @click="listPage++">Далее</button></nav>
    </footer>
  </section>
  <dialog ref="reviewDialog" class="cms-review" aria-labelledby="review-title" @cancel="reviewBusy && $event.preventDefault()">
    <header><h2 id="review-title">Сохранённый черновик</h2><button class="editor-button" :disabled="reviewBusy" @click="reviewDialog.close()">Закрыть</button></header>
    <p v-if="reviewBusy" role="status">Загружаем черновик с сервера…</p>
    <p v-if="reviewError" role="alert">{{ reviewError }}</p>
    <template v-if="reviewed">
      <h3>{{ reviewed.draft.title }}</h3>
      <p v-if="isDirty">На этом устройстве есть дополнительные правки. Они доступны в редакторе.</p>
      <p v-if="publishedReview" role="status">Страница опубликована.</p>
      <p v-else>Посетители увидят этот материал после публикации.</p>
      <div class="review-actions">
        <button v-if="!publishedReview && reviewed.permissions?.can_publish" class="review-publish" :disabled="reviewBusy" @click="publishReview">Опубликовать просмотренную версию</button>
        <button v-if="!publishedReview" :disabled="reviewBusy || !!page?.cmsPending" @click="refreshReview">Обновить предпросмотр</button>
        <a v-if="publishedReview?.path && publishedReview.path.startsWith('/') && !publishedReview.path.startsWith('//')" :href="publishedReview.path" target="_blank" rel="noopener">Открыть на сайте</a>
      </div>
      <PageRenderer :blocks="toEditorBlocks(reviewed.draft.content)" :navigation-enabled="false" />
      <button class="editor-button" :disabled="reviewBusy" @click="reviewDialog.close(); editing = true">Открыть редактор</button>
    </template>
  </dialog>
  <dialog ref="propertiesDialog" class="cms-properties" aria-labelledby="props-title" @cancel="savingProperties && $event.preventDefault()">
    <form @submit.prevent="saveProperties"><fieldset :disabled="savingProperties">
      <h2 id="props-title">Свойства страницы</h2>
      <nav aria-label="Настройки страницы"><button type="button" :aria-pressed="!searchSettings" @click="searchSettings=false">Основное</button><button type="button" :aria-pressed="searchSettings" @click="searchSettings=true">Адрес и поиск</button></nav>
      <div class="property-fields"><div v-show="!searchSettings">
      <label>Название <input @invalid="searchSettings=false" v-model.trim="form.title" required maxlength="200" /></label>
      <label>Родительская страница <select v-model="form.parent" :disabled="page?.permissions?.can_move === false">
        <option :value="null">Корень сайта</option>
        <option v-if="form.parent && !parentChoices.some(p => p.id === form.parent)" :value="form.parent">Текущий раздел</option>
        <option v-for="parent in parentChoices.filter(p => p.id !== page?.backendId)" :key="parent.id" :value="parent.id">{{ parent.title }} · {{ parent.path }}</option>
      </select></label>
      </div><div v-show="searchSettings">
        <label>Часть адреса страницы <input @invalid="searchSettings=true" v-model.trim="form.slug" pattern="[a-z0-9]+(-[a-z0-9]+)*" maxlength="200" /></label>
        <label>Заголовок для поиска <input v-model="form.seoTitle" maxlength="200" /></label>
        <label>Описание для поиска <textarea v-model="form.seoDescription" maxlength="500" /></label>
      </div>
      <p>Сохранится черновик всей страницы. Посетители увидят изменения после публикации.</p>
      <p v-if="propertyError" role="alert">{{ propertyError }}</p>
      </div><footer><button class="editor-button editor-button--primary">Сохранить черновик</button>
      <button class="editor-button" type="button" @click="propertiesDialog.close()">Закрыть</button></footer>
    </fieldset></form>
  </dialog>
    <form v-if="newPageOpen" 
    class="page-dialog" 
    role="dialog" 
    aria-label="Новая страница" 
    @submit.prevent="submitNewPage" 
    @keydown.esc="newPageOpen = false">
      <label>Название новой страницы
        <input 
        v-model="newPageTitle" 
        autofocus required maxlength="200" />
      </label>
      <button type="submit" class="editor-button editor-button--primary"
      :disabled="!newPageTitle.trim()">
        Создать страницу
      </button>
      <button class="editor-button"
      type="button" 
      @click="newPageOpen = false">
      Отмена
      </button>
    </form>
  <div class="builder-page" v-show="editing">
    <dialog ref="serverDialog" style="width:90vw;max-height:90vh;overflow:auto;padding:24px">
      <template v-if="serverPreview">
        <h2>Серверный черновик · ревизия {{ serverPreview.draft_revision }}</h2>
        <p>{{ serverPreview.draft.title }} · {{ serverPreview.draft.draft_path }}</p>
        <button class="editor-button" @click="serverDialog.close()">Закрыть</button>
        <button v-if="page?.cmsConflict" class="editor-button" @click="useServerVersion">Экспортировать локальную и принять серверную</button>
        <details><summary>Документ сервера для сравнения</summary><pre>{{ JSON.stringify(serverPreview.draft, null, 2) }}</pre></details>
        <PageRenderer :blocks="toEditorBlocks(serverPreview.draft.content)" :navigation-enabled="false" />
      </template>
    </dialog>
    <dialog ref="moveDialog" class="move-dialog" aria-labelledby="move-block-title">
      <form @submit.prevent="confirmBlockMove">
        <h2 id="move-block-title">Переместить блок</h2>
        <p v-if="movingBlockTitle">«{{ movingBlockTitle }}»</p>
        <template v-if="moveTargets.length">
          <label for="move-destination">Место назначения</label>
          <select id="move-destination" v-model="destination" autofocus>
            <option value="" disabled>Выберите место</option>
            <option v-for="target in moveTargets" :key="JSON.stringify(target.parentId)" :value="JSON.stringify(target.parentId)">{{ target.label }}</option>
          </select>
          <p>Блок будет добавлен в конец выбранного места.</p>
        </template>
        <p v-else>На этой странице нет другого подходящего места для этого блока.</p>
        <p v-if="structureError" role="alert">{{ structureError }}</p>
        <div class="move-dialog-actions">
          <button type="button" class="editor-button" @click="moveDialog.close()">Отмена</button>
          <button v-if="moveTargets.length" type="submit" class="editor-button editor-button--primary" :disabled="destination === ''">Переместить</button>
        </div>
      </form>
    </dialog>

    <div v-if="pendingImport" 
      class="page-dialog" 
    role="dialog" 
    aria-label="Подтверждение импорта">
      <p>Заменить блоки страницы «{{ page?.title }}» содержимым файла? Операцию можно отменить.</p>
      <button class="editor-button editor-button--primary"
      type="button" 
      @click="confirmImport">
      Заменить блоки
    </button>
      <button class="editor-button"
      type="button" 
      @click="pendingImport = null">
      Отмена
    </button>
    </div>
    <p v-if="notice" role="status">{{ notice }}</p>
    <p role="status" aria-live="polite">{{ localSaveLabel }}</p>
    <button v-if="localRecoveryAvailable" type="button" class="editor-button" @click="recoverLocalDraft">Восстановить локальную копию</button>
    <header v-show="editing && !cleanPreview" class="builder-header" :inert="!storageReady">
      <button class="editor-button" @click="editing = false">← К страницам</button>
      <h1>{{ page?.title || 'Конструктор АОКБ' }}</h1>



    <div class="header-actions">
      <button 
      type="button" 
      class="editor-button" :disabled="!canUndo" 
      title="Отмена (Ctrl/Cmd+Z)" @click="restoreHistory(-1)">
      <UIcon name="i-tabler-arrow-back-up" :size="16" mode="svg" aria-hidden="true" /> Отмена
    </button>
      <button 
      type="button" 
      class="editor-button" :disabled="!canRedo" 
      title="Повторить (Ctrl/Cmd+Shift+Z)" @click="restoreHistory(1)">
      <UIcon name="i-tabler-arrow-forward-up" :size="16" mode="svg" aria-hidden="true" /> Повторить
    </button>

      <details ref="extraActions" class="extra-actions" @keydown.esc.stop="extraActions.open = false; extraActions.querySelector('summary').focus()" @focusout="extraActions && !extraActions.contains($event.relatedTarget) && (extraActions.open = false)">
        <summary class="editor-button" aria-label="Действия со страницей"><UIcon name="i-tabler-dots" :size="16" mode="svg" aria-hidden="true" /> Ещё</summary>
        <div class="extra-actions-list">
      <button type="button" class="editor-button" :disabled="!storageReady || localSaveState.status === 'saving'" @click="saveLocalDraft">Сохранить локально</button>
      <button class="editor-button" :disabled="!page?.backendId || page.backendStore !== 'cms-v1'" @click="openServerPreview">Черновик сервера</button>
          <button type="button" class="editor-button" @click="importLegacyDrafts">Импортировать прежние черновики</button>
          <button type="button" class="editor-button" @click="exportPage(); extraActions.open = false; extraActions.querySelector('summary').focus()">Экспорт JSON</button>
          <button type="button" class="editor-button" @click="importInput.click(); extraActions.open = false; extraActions.querySelector('summary').focus()">Импорт JSON</button>
          <RouterLink to="/preview" target="_blank" class="editor-button" @click="extraActions.open = false; extraActions.querySelector('summary').focus()">Предпросмотр в новой вкладке</RouterLink>
        </div>
      </details>
      <input ref="importInput" type="file" hidden accept=".json,application/json" @change="importPage" />
      <span class="draft-status" role="status" aria-live="polite">{{ saveLabel }}</span>
      <button type="button" class="editor-button editor-button--primary" :disabled="!page || saveState.status === 'saving'" @click="saveCurrentPage"><UIcon name="i-tabler-device-floppy" :size="16" mode="svg" aria-hidden="true" /> Сохранить черновик</button>
      </div>
    </header>

    <p v-if="saveState.error" role="alert">{{ saveState.error }}. Локальное сохранение работает независимо; его состояние показано отдельно.</p>
    <CatalogPublicationReadiness v-if="page?.permissions?.can_publish" :key="currentPageId" :blocks="blocks" :scope="currentPageId" />

    <p v-if="loadError" role="status">{{ loadError }}</p>
    <p v-if="storageError" role="alert">{{ storageError }}</p>
    <p v-if="structureError" role="alert">Не удалось выполнить действие: {{ structureError }}</p>
    <div class="builder-layout" :inert="!storageReady" :class="{ 'no-navigator': !showNavigator, 'no-properties': !showProperties }">
      <aside id="builder-navigator" v-show="showNavigator" class="sidebar navigator-sidebar" :class="{ 'navigator-sidebar--split': showSplitNavigator }" aria-label="Блоки страницы">
        <div v-show="!showSplitNavigator" class="navigator-switch" role="group" aria-label="Левая панель">
          <button class="editor-button editor-button--compact" type="button" :aria-pressed="navigatorView === 'structure'" @click="navigatorView = 'structure'"><UIcon name="i-tabler-sitemap" :size="15" mode="svg" aria-hidden="true" />Структура</button>
          <button class="editor-button editor-button--compact" type="button" :aria-pressed="navigatorView === 'library'" @click="navigatorView = 'library'"><UIcon name="i-tabler-books" :size="15" mode="svg" aria-hidden="true" />Библиотека</button>
        </div>
        <div v-show="navigatorView === 'structure' || showSplitNavigator" class="navigator-content">
          <h3 v-if="showSplitNavigator" class="navigator-section-title">Структура страницы</h3>
          <BuilderTree :blocks="blocks" :selected-id="selectedId" @select="selectFromTree" @move="moveBlockById" @duplicate="duplicateBlock" @visibility="toggleVisibility" @lock="toggleLock" @remove="removeBlock" />
        </div>
        <div v-show="navigatorView === 'library' || showSplitNavigator" class="navigator-content">
          <BlockPalette @add-block="addBlock" @add-preset="addPreset" />
        </div>
      </aside>

      <main class="workspace" aria-label="Полотно страницы">
        <div class="workspace-toolbar">
          <h2 v-if="cleanPreview" class="preview-title">{{ page?.title ?? 'Страница не выбрана' }}</h2>
          <div v-if="!cleanPreview" class="panel-controls" role="group" aria-label="Панели редактора">
            <button v-if="!canvasExpanded" class="editor-button editor-button--compact" type="button" aria-controls="builder-navigator" :aria-pressed="navigatorVisible" @click="navigatorVisible = !navigatorVisible">Блоки</button>
            <button v-if="!canvasExpanded" class="editor-button editor-button--compact" type="button" aria-controls="builder-properties" :aria-pressed="propertiesVisible" @click="propertiesVisible = !propertiesVisible"><UIcon name="i-tabler-adjustments" :size="15" mode="svg" aria-hidden="true" />Свойства</button>
            <button class="editor-button editor-button--compact" type="button" @click="canvasExpanded = !canvasExpanded"><UIcon :name="canvasExpanded ? 'i-tabler-minimize' : 'i-tabler-maximize'" :size="15" mode="svg" aria-hidden="true" />{{ canvasExpanded ? 'Вернуть панели' : 'Развернуть полотно' }}</button>
          </div>
          <div class="workspace-view-controls" role="group" aria-label="Режим редактора">
          <button class="editor-button" type="button" @click="cleanPreview = !cleanPreview"><UIcon :name="cleanPreview ? 'i-tabler-pencil' : 'i-tabler-eye'" :size="16" mode="svg" aria-hidden="true" />{{ cleanPreview ? 'Вернуться в редактор' : 'Предпросмотр' }}</button>
      <button v-if="cleanPreview && page?.permissions?.can_publish" class="editor-button" :disabled="saveState.status === 'saving'" @click="pageAction(publishPage)">{{ page.cmsPending ? 'Проверить результат операции' : 'Сохранить и опубликовать' }}</button>
          <div class="device-switch"
          role="group" aria-label="Ширина предпросмотра">
            <button v-for="device in ['desktop','tablet','mobile']" 
            :key="device" class="editor-button" type="button" 
            :aria-pressed="deviceMode === device" 
            @click="deviceMode = device">
            <UIcon :name="{ desktop: 'i-tabler-device-desktop', tablet: 'i-tabler-device-tablet', mobile: 'i-tabler-device-mobile' }[device]" :size="16" mode="svg" aria-hidden="true" />
            {{ { desktop: 'ПК', tablet: 'Планшет', mobile: 'Телефон' }[device] }}
          </button>
          </div>
          </div>
        </div>
        <nav v-if="!cleanPreview && selectionPath.length > 1" class="selection-path" aria-label="Путь выбранного блока">
          <template v-for="(item,index) in selectionPath" :key="item.id">
            <span v-if="index" class="selection-path-separator" aria-hidden="true">›</span>
            <button class="editor-button editor-button--compact editor-button--quiet" type="button" @click="selectFromTree(item.id)" :aria-current="index === selectionPath.length - 1 ? 'location' : undefined">{{ item.title }}</button>
          </template>
        </nav>
        <div v-show="!cleanPreview" class="workspace-edit-tools">
        <div v-if="!cleanPreview" class="canvas-insert">
          <InsertBlockZone ref="canvasInsert" :index="blocks.length" :depth="0" :siblings="blocks" label="Добавить в конец страницы" />
        </div>
        <section v-show="showCanvasEdit || showCanvasActions || activeTextField" class="block-command-bar" aria-label="Панель выбранного блока">
          <div v-if="showCanvasEdit || showCanvasActions" class="block-command-actions" role="group" aria-label="Действия с блоком">
            <button v-if="showCanvasEdit" class="editor-button editor-button--compact" type="button" @click="editSelectedBlock()">{{ selectionLocked ? 'Показать свойства' : 'Редактировать блок' }}</button>
            <BlockActions v-if="showCanvasActions" :key="selectedId"
              :block="selectedBlock" :can-move-up="canMoveSelected(-1)" :can-move-down="canMoveSelected(1)"
              @move="moveBlockById" @duplicate="duplicateBlock" @visibility="toggleVisibility"
              @lock="toggleLock" @remove="removeBlock" />
          </div>
          <div ref="textToolbarTarget" />
        </section>
        </div>
        <div ref="canvasHost" class="page-canvas-scroll">
          <div class="canvas-tools">
            <span>{{ VIEWPORTS[deviceMode] }} px</span>
            <label class="scale-control">Масштаб <select v-model="scaleMode"><option value="fit">Вписать</option><option value="actual">100%</option></select><span>{{ Math.round(previewScale * 100) }}%</span></label>
            <button v-if="!cleanPreview" class="editor-button editor-button--compact" type="button" :disabled="!selectedId" @click="scrollToSelectedBlock">К выбранному блоку</button>
          </div>
          <div class="frame-stage" :style="{width:`${VIEWPORTS[deviceMode] * previewScale}px`,height:`${800 * previewScale}px`}">
          <iframe
            ref="previewFrame"
            class="page-preview-frame"
            :style="{ width: previewWidth, height:'800px', transform:`scale(${previewScale})`, transformOrigin:'top left' }"
            :src="previewUrl"
            title="Адаптивный предпросмотр страницы"
            @load="sendPreviewState"
          />
          </div>
        </div>
      </main>

      <aside id="builder-properties" v-show="showProperties" class="sidebar settings-sidebar" aria-label="Настройки выбранного блока" @focusin="onSettingsFocus">
        <p v-if="lockSource" class="draft-status" role="status">
          {{ lockSource.id === selectedId ? 'Блок заблокирован.' : `Настройки заблокированы родительским блоком «${lockSource.title}».` }}
          <button v-if="lockSource.id !== selectedId" class="editor-button editor-button--compact" type="button" @click="selectFromTree(lockSource.id)">Выбрать родительский блок</button>
        </p>
        <BlockSettings v-else
          ref="blockSettings"
          :key="JSON.stringify([currentPageId, selectedId])"
          :block="selectedBlock"
          :document-blocks="blocks"
          @update-block="updateBlock"
        />
      </aside>
    </div>
  </div>
</template>

<style scoped>
.cms-review { box-sizing:border-box;width:min(1100px,calc(100% - 24px));max-height:90dvh;overflow:auto;padding:24px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-lg);background:var(--editor-surface);color:var(--editor-ink);font-family:var(--font-sans,Montserrat,Arial,sans-serif) }
.cms-review header {position:sticky;top:-24px;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 0;background:var(--editor-surface);z-index:2;border-bottom:2px solid var(--editor-accent)}
.cms-review button {padding:8px 14px;border:1px solid var(--editor-border);border-radius:6px;background:var(--editor-surface);font:inherit}
.cms-review .review-publish {background:var(--editor-accent);color:var(--brand-graphite-dark);font-weight:600}
.review-actions {display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:16px 0}
.cms-review button:disabled {opacity:.5;cursor:default}
.cms-review::backdrop {background:rgb(49 59 72 / 42%)}

.cms-properties,.cms-pages { box-sizing:border-box;font:15px/1.45 var(--font-sans, Montserrat, Arial, sans-serif);color:var(--editor-ink);background:var(--editor-surface) }
.cms-properties *, .cms-pages * { box-sizing:border-box;min-width:0 }
.cms-pages { max-width:1100px;margin:20px auto;padding:0 clamp(12px,3vw,32px) }
.cms-pages header,.cms-pages footer,.cms-properties footer,.cms-properties nav { display:flex;align-items:center;gap:10px;flex-wrap:wrap }
.cms-pages header,.cms-pages footer { justify-content:space-between;margin:12px 0 }
.cms-pages h1,.cms-properties h2 { font-weight:700;font-size:clamp(20px,2vw,28px);margin:0 }
.cms-pages label,.cms-properties label { display:grid;gap:5px;font-weight:600 }
.cms-pages input,.cms-properties :is(input,textarea,select) { width:100%;max-width:100%;font:inherit;font-weight:400;border:1px solid var(--editor-ink-soft);border-radius:6px;padding:8px;background:var(--editor-surface) }
.cms-pages input { max-width:380px }
.cms-pages ul { list-style:none;padding:0;margin:14px 0;border-top:1px solid var(--editor-border) }
.cms-pages li { display:grid;grid-template-columns:minmax(0,1fr) auto auto auto;gap:8px;align-items:center;padding:9px 0;border-bottom:1px solid var(--editor-border) }
.cms-pages strong,.cms-pages small { display:block;overflow-wrap:anywhere }
.cms-pages small { color:var(--editor-ink-soft);font-size:13px }
.cms-pages :is(button,summary),.cms-properties button { display:inline-flex;align-items:center;justify-content:center;cursor:pointer;border:1px solid var(--editor-border);border-radius:7px;background:var(--editor-surface);color:var(--editor-ink);padding:7px 12px;font:inherit }
.cms-pages .editor-button--primary,.cms-properties .editor-button--primary,.cms-properties button[aria-pressed=true] { background:var(--editor-accent);color:var(--brand-graphite-dark);font-weight:600;border-color:var(--editor-accent) }
.cms-pages button:disabled,.cms-properties button:disabled {opacity:.5}
.cms-pages details { position:relative }
.page-menu { position:absolute;z-index:3;right:0;top:100%;display:grid;gap:6px;width:min(240px,80vw);padding:8px;background:var(--editor-surface);border:1px solid var(--editor-border);border-radius:8px;box-shadow:var(--editor-shadow-menu) }
.cms-pages li:nth-last-child(-n+2) .page-menu { top:auto;bottom:100% }
.cms-properties { position:fixed;inset:0;margin:auto;width:min(560px,calc(100% - 24px));height:min(490px,calc(100dvh - 24px));max-height:none;overflow:hidden;padding:0;border:1px solid var(--editor-border);border-radius:12px }
.cms-properties::backdrop {background:rgb(49 59 72 / 42%)}
.cms-properties form,.cms-properties fieldset {height:100%;margin:0;min-inline-size:0}
.cms-properties fieldset {display:flex;flex-direction:column;gap:12px;border:0;padding:clamp(12px,3vw,24px)}
.property-fields {flex:1;min-height:0;overflow:auto;scrollbar-gutter:stable}
.property-fields label {margin:0 0 12px}
.property-fields p {font-size:14px;color:var(--editor-ink-soft)}
.cms-properties footer {border-top:1px solid var(--editor-border);padding-top:12px}
@media(max-width:620px){.cms-pages li{grid-template-columns:auto auto 1fr}.cms-pages li>div:first-child{grid-column:1/-1}.cms-pages details{justify-self:end}.cms-pages :is(button,summary){padding:6px 9px}}
.cms-pages header { border-bottom:3px solid var(--editor-accent);padding-bottom:14px }
.cms-pages :is(button,summary):hover,.cms-properties button:hover {border-color:var(--editor-accent)}
.cms-pages :focus-visible,.cms-properties :focus-visible {outline:2px solid var(--editor-ink);outline-offset:2px}
.page-menu .delete-action {color:var(--editor-danger)}
.block-command-bar { display:grid; gap:4px; }
.block-command-actions { display:flex; flex-wrap:wrap; gap:4px; }
.builder-page { 
  --surface:var(--editor-surface); 
  --line:var(--editor-border); 
  --ink:var(--editor-ink); 
  box-sizing:border-box;
  padding:20px; 
  min-height:100vh; 
  min-height:100dvh;
  background:var(--editor-canvas); 
  color:var(--ink); 
  font-family:'Montserrat',system-ui,sans-serif; 
}
.builder-header { 
  display:flex; 
  flex-wrap:wrap; 
  align-items:center; 
  justify-content:space-between; 
  gap:8px 14px; padding:8px 12px;
  margin-bottom:12px;
  border:1px solid var(--line); 
  border-radius:var(--editor-radius-lg); 
  background:var(--editor-surface); 
}
h1 { 
  margin:0; 
  font-size:16px;
  letter-spacing:-.5px; 
}
.page-selector { flex:1 1 160px; min-width:0; }
.page-selector select { width:100%; max-width:320px; }
.page-selector,.header-actions,.workspace-view-controls,.panel-controls { 
  display:flex; 
  align-items:center; 
  flex-wrap:wrap;
  gap:8px; 
}
select {
  min-height: var(--editor-control-height);
  padding: 6px var(--editor-space-2);
  border: 1px solid var(--editor-border);
  border-radius: var(--editor-radius-sm);
  background: var(--editor-surface);
  color: var(--editor-ink);
  font-size: var(--editor-control-font);
}
.draft-status { font-size:12px; color:var(--editor-ink-soft); }
.extra-actions { position:relative; }
.extra-actions summary { list-style:none; }
.extra-actions summary::-webkit-details-marker { display:none; }
.extra-actions-list {
  position:absolute;
  z-index:40;
  inset-inline-start:0;
  top:calc(100% + 4px);
  display:grid;
  gap:4px;
  width:max-content;
  max-width:calc(100vw - 32px);
  padding:6px;
  background:var(--editor-surface);
  border:1px solid var(--line);
  border-radius:var(--editor-radius-md);
  box-shadow:var(--editor-shadow-menu);
}
.extra-actions-list .editor-button { justify-content:flex-start; }
.builder-page .builder-layout {
  --navigator-width: 252px;
  --properties-width: 310px;
  display:grid; 
  grid-template-columns:var(--navigator-width) minmax(0,1fr) var(--properties-width);
  align-items:start; 
  gap:16px; 
}
.builder-page .builder-layout.no-navigator {
  grid-template-columns:minmax(0,1fr) var(--properties-width);
} 
.builder-page .builder-layout.no-properties { 
  grid-template-columns:var(--navigator-width) minmax(0,1fr);
} 
.builder-page .builder-layout.no-navigator.no-properties {
  grid-template-columns:minmax(0,1fr); 
}
.sidebar { 
  box-sizing:border-box;
  min-width:0; 
  background:var(--editor-surface); 
  padding:16px; 
  border:1px solid var(--line); 
  border-radius:var(--editor-radius-lg); 
  max-height:calc(100vh - 40px); 
  max-height:calc(100dvh - 40px);
  overflow:auto; 
  position:sticky; 
  top:20px; 
}
.navigator-sidebar { display:flex; flex-direction:column; padding:10px; overflow:hidden; }
.navigator-content { flex:1 1 auto; min-height:0; overflow:auto; }
.navigator-sidebar--split { display:grid; grid-template-rows:minmax(0, 1.1fr) minmax(0, .9fr); gap:10px; }
.navigator-sidebar--split .navigator-content { flex:auto; }
.navigator-section-title { position:sticky; top:0; z-index:1; margin:0; padding:4px 0 8px; background:var(--editor-surface); color:var(--editor-ink); font-size:13px; }
.navigator-switch {
  display:grid;
  grid-template-columns:1fr 1fr;
  gap:var(--editor-space-1);
  margin-bottom:var(--editor-space-2);
}
.canvas-insert {
  border:1px dashed var(--editor-border);
  border-radius:var(--editor-radius-sm);
}
.workspace { 
  min-width:0; 
  padding:10px;
  background:var(--editor-surface); 
  border:1px solid var(--line); 
  border-radius:var(--editor-radius-lg); 
}
.workspace-toolbar,.workspace-edit-tools {
  display:flex;
  flex-wrap:wrap;
  gap:6px 10px;
  align-items:center;
  margin-bottom:8px;
}
.workspace-toolbar { justify-content:space-between; }
.workspace-edit-tools { align-items:flex-start; }
.preview-title { font-size:15px; margin:0; overflow-wrap:anywhere; }
.device-switch { display:flex; flex-wrap:wrap; gap:4px; }
.page-canvas-scroll { min-width:0; width:100%; box-sizing:border-box; overflow:auto; padding:10px; background:var(--editor-canvas); border:1px solid var(--line); border-radius:10px; }
.canvas-tools { display:flex; flex-wrap:wrap; align-items:center; gap:6px 10px; font-size:12px; color:var(--editor-ink-soft); margin-bottom:8px; }
.scale-control { display:flex; gap:6px; align-items:center; }
.scale-control select { padding:3px 5px; min-height:28px; }
.canvas-tools > button { margin-inline-start:auto; }
.frame-stage {
  position:relative;
  margin:0 auto;
  overflow:hidden;
  box-shadow:0 8px 32px #313b4815;
}
.page-preview-frame { display:block; border:0; max-width:none; min-width:0; background:var(--editor-surface); }
.selection-path { display:flex; align-items:center; gap:var(--editor-space-1); min-width:0; margin-bottom:var(--editor-space-2); padding:2px 0; overflow-x:auto; }
.selection-path button { flex:0 0 auto; max-width:220px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.selection-path-separator { flex:0 0 auto; color:var(--editor-ink-soft); font-size:13px; }
.settings-sidebar { scroll-padding-top:88px; }
.move-dialog { width:min(480px, calc(100vw - 32px)); margin:auto; padding:20px; border:1px solid var(--line); border-radius:var(--editor-radius-lg); background:var(--editor-surface); color:var(--ink); }
.move-dialog::backdrop { background:#313b4866; }
.move-dialog form { display:grid; gap:10px; }
.move-dialog :is(h2,p) { margin:0; overflow-wrap:anywhere; }
.move-dialog select { width:100%; min-width:0; }
.move-dialog-actions { display:flex; justify-content:flex-end; flex-wrap:wrap; gap:8px; }
.page-dialog { display:flex; flex-wrap:wrap; gap:12px; align-items:end; padding:18px; margin-bottom:16px; background:var(--editor-surface); border:1px solid var(--editor-accent); border-radius:var(--editor-radius-lg); }
.page-dialog p { flex:1 1 100%; margin:0; }
.page-dialog label { display:grid; gap:6px; color:var(--editor-ink-soft); font-size:12px; }
.page-dialog input { box-sizing:border-box; width:min(100%, 360px); min-height:var(--editor-control-height); padding:6px 8px; border:1px solid var(--editor-border); border-radius:var(--editor-radius-sm); background:var(--editor-surface); color:var(--editor-ink); font-size:var(--editor-control-font); }
.page-properties { display:grid; gap:10px; padding:12px 20px; }
.page-properties > summary { cursor:pointer; }
.page-properties > label { display:grid; gap:4px; color:var(--editor-ink-soft); font-size:12px; }
.page-properties :is(input, textarea, select) { box-sizing:border-box; width:100%; max-width:520px; min-width:0; padding:6px 8px; border:1px solid var(--editor-border); border-radius:var(--editor-radius-sm); background:var(--editor-surface); color:var(--editor-ink); font-size:var(--editor-control-font); }
.page-properties textarea { min-height:70px; resize:vertical; }
.page-properties > p { margin:0; color:var(--editor-ink-soft); font-size:12px; }
.builder-page > [role=alert] {
  background:#fff1ee;
  color:#8d3025;
  padding:12px;
  border-radius:8px;
  font-size:13px}
.builder-page > [role=status] {
  font-size:12px;
  color:#586575
}
@media(max-width:1150px) {
  .builder-page .builder-layout { --navigator-width:224px; --properties-width:280px; }
}
@media(min-width:1600px) {
  .builder-page .builder-layout { --navigator-width:300px; }
}
@media (min-width:901px) and (max-width:1100px) {
  .builder-page .builder-layout { grid-template-columns:200px minmax(0,1fr); }
  .builder-page .builder-layout.no-navigator { grid-template-columns:minmax(0,1fr); }
  .navigator-sidebar { grid-column:1; grid-row:1; }
  .builder-layout:not(.no-navigator) .workspace { grid-column:2; grid-row:1; }
  .builder-layout.no-navigator .workspace { grid-column:1; grid-row:1; }
  .settings-sidebar { grid-column:1 / -1; grid-row:2; position:static; max-height:none; }
}
@media(max-width:900px) {
  .builder-page { padding:10px; }
  .builder-page .builder-layout { display:flex; flex-direction:column; }
  .workspace,.sidebar { width:100%; box-sizing:border-box; }
  .sidebar { position:static; max-height:360px; }
  .header-actions { width:100%; }
  .builder-header { padding:8px; }
  .workspace-view-controls { gap:6px; }
}
</style>
