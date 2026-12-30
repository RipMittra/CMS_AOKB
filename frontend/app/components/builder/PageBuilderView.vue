<script setup>
import { useConfirmDialog } from "~/composables/useConfirmDialog.js"
const { ask: confirmAction } = useConfirmDialog()
import { useNotifications, useNotificationSource, useTransportErrorSource } from "~/composables/useNotifications.js"
import { computed, ref, shallowRef, watch, onMounted, provide, inject, nextTick } from 'vue'
import { RouterLink } from 'vue-router'
import { useBuilderPreview } from './composables/useBuilderPreview.js'
import { useBuilderSelection } from './composables/useBuilderSelection.js'
import { useBuilderShortcuts } from './composables/useBuilderShortcuts.js'
import { usePageImportExport } from './composables/usePageImportExport.js'
import { selectableBlocks, toggleSubtree, removeSelectedBlocks } from '../../shared/blocks/bulkSelection.js'
import BuilderTree from './tree/BuilderTree.vue'
import { findBlock, getMoveDestinations, validateBlockTree } from '../../shared/blocks/tree.js'

import BlockPalette from './BlockPalette.vue'
import BlockActions from './BlockActions.vue'
import BlockSettings from './settings/BlockSettings.vue'
import InsertBlockZone from './tree/InsertBlockZone.vue'
import { usePageBuilder } from '../../composables/usePageBuilder.js'
import { VIEWPORTS } from '../../shared/blockStyles.js'
import { blockPath } from '../../shared/editorDesign.js'
import { toEditorBlocks } from '../../shared/pageDocument.js'
import { getLayoutDefinition } from '../../shared/blocks/layouts.js'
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
useTransportErrorSource(structureError)
const editing = ref(false)
const pageSearch = ref('')
const listingReady = ref(false)

const reviewDialog = ref(null)
const reviewed = ref(null)
const reviewBusy = ref(false)
const reviewError = ref('')
const publicationObstacle = ref('')
const notify = useNotifications()
watch(currentPageId, () => { publicationObstacle.value = '' })

// Обновление предпросмотра
async function refreshReview() {
  reviewBusy.value = true
  reviewError.value = ''

  try {
    reviewed.value = await getServerDraft()
  } catch (error) {
    reviewError.value = error.message
  } finally {
    reviewBusy.value = false
  }
}

// Открытие предпросмотра страницы
async function reviewPage(item) {
  selectPage(item.id)

  reviewed.value = null
  reviewError.value = ''
  reviewBusy.value = true

  reviewDialog.value.showModal()

  try {
    reviewed.value = await getServerDraft()
  } catch (error) {
    reviewError.value = error.message
  } finally {
    reviewBusy.value = false
  }
}

async function publishFromReview() {
  if (!reviewed.value || !page.value) return
  reviewBusy.value = true
  reviewError.value = ''
  try {
    await publishReviewedPage(page.value.id, reviewed.value)
    reviewDialog.value.close()
  } catch (error) {
    reviewError.value = error.message
    if (error.status === 409 && error.code?.startsWith('directory_')) {
      notify.error(error.message || 'Публикация заблокирована: проверьте связи каталога.')
    }
  } finally {
    reviewBusy.value = false
  }
}

// Публикация страницы из меню «Ещё»
async function publishFromMenu(item) {
  if (
    deleting.value ||
    !storageReady.value ||
    item.cmsPending ||
    item.backendStore !== 'cms-v1' ||
    !item.permissions?.can_publish
  ) {
    return
  }

  selectPage(item.id)

  if (
    page.value?.id !== item.id ||
    saveState.value.status === 'saving'
  ) {
    deletionMessage.value =
      'Дождитесь завершения операции со страницей.'
    return
  }

  deleting.value = true
  deletionMessage.value = ''

  try {
    const draft = await getServerDraft()

    if (!draft.permissions?.can_publish) {
      throw new Error(
        'У вас нет прав на публикацию этой страницы.'
      )
    }

    const updating = draft.publication?.is_active

    let message = updating
      ? `Обновить публикацию страницы «${draft.draft.title}»?`
      : `Опубликовать страницу «${draft.draft.title}»?`

    if (isDirty.value) {
      message +=
        '\n\nНа этом устройстве есть несохранённые на сервере правки. Они не будут опубликованы.'
    }

    if (!await confirmAction(message)) {
      return
    }

    const result = await publishReviewedPage(
      item.id,
      draft
    )

    deletionMessage.value = updating
      ? `Публикация страницы «${result.draft.title}» обновлена.`
      : `Страница «${result.draft.title}» опубликована.`

  } catch (error) {
    deletionMessage.value =
      error.message || 'Не удалось опубликовать страницу.'
    if (error.status === 409 && error.code?.startsWith('directory_')) {
      deleting.value = false
      await reviewPage(item)
      reviewError.value = error.message
      notify.error(error.message || 'Публикация заблокирована: проверьте связи каталога.')
    }
  } finally {
    deleting.value = false
  }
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
    else if (await confirmAction('Снять страницу «' + item.title + '» с публикации?')) await pageAction(unpublishPage)
    deletionMessage.value = structureError.value
  } finally { deleting.value = false }
}
const deleting = ref(false)
const deletionMessage = ref('')
async function confirmDeletion(item) {
  if (deleting.value || !await confirmAction('Удалить страницу «' + item.title + '» ' +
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
const pageList = ref(null)
const pageSize = ref(6)
const pageCount = computed(() => Math.max(1, Math.ceil(filteredPages.value.length / pageSize.value)))
const visiblePages = computed(() => filteredPages.value.slice((listPage.value-1)*pageSize.value,listPage.value*pageSize.value))
watch(pageSearch, () => { listPage.value = 1 })
watch(pageCount, count => { listPage.value = Math.min(listPage.value,count) })
watch([pageList, filteredPages, loadError, storageError], ([list], _, onCleanup) => {
  if (!list) return
  const section = list.closest('.cms-pages')
  const footer = section.querySelector('footer')
  let frame = 0
  const measure = () => {
    frame = 0
    const firstRow = list.firstElementChild
    if (!firstRow || !list.getClientRects().length) return
    const rowHeight = firstRow.getBoundingClientRect().height
    if (!rowHeight) return
    const listStyle = getComputedStyle(list)
    const footerStyle = getComputedStyle(footer)
    const sectionStyle = getComputedStyle(section)
    const margin = (style, name) => parseFloat(style[name]) || 0
    const footerSpace = footer.getBoundingClientRect().height
      + Math.max(margin(listStyle, 'marginBottom'), margin(footerStyle, 'marginTop'))
      + Math.max(margin(footerStyle, 'marginBottom'), margin(sectionStyle, 'marginBottom'))
    const available = document.documentElement.clientHeight
      - (firstRow.getBoundingClientRect().top + window.scrollY) - footerSpace
    // On very small screens, allow normal scrolling instead of single-row pages.
    const nextSize = Math.max(3, Math.floor(available / rowHeight))
    if (nextSize === pageSize.value) return
    const firstIndex = (listPage.value - 1) * pageSize.value
    pageSize.value = nextSize
    listPage.value = Math.floor(firstIndex / nextSize) + 1
  }
  const schedule = () => {
    if (!frame) frame = requestAnimationFrame(measure)
  }
  const observer = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(schedule)
  for (const element of [section.querySelector('header'), section.querySelector('label'), footer, section.closest('.cms-shell')?.querySelector('.cms-sidebar')]) {
    if (element) observer?.observe(element)
  }
  window.addEventListener('resize', schedule)
  schedule()
  onCleanup(() => {
    observer?.disconnect()
    window.removeEventListener('resize', schedule)
    if (frame) cancelAnimationFrame(frame)
  })
}, { flush: 'post' })
const searchSettings = ref(false)
function openPage(item) {
  selectPage(item.id)
  editing.value = true
}
const membershipRoute = useRoute()
watch([() => membershipRoute.query.editPage, pages, storageReady], ([id,items,ready]) => {
  if (!ready || typeof id !== 'string') return
  const found=items.find(item=>String(item.backendId)===id)
  if (found) openPage(found)
}, {immediate:true})
const previewEmployeeId = ref('')
provide('previewEmployeeId', previewEmployeeId)
watch(currentPageId, () => { previewEmployeeId.value = '' })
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
  publicationObstacle.value = ''
  try { await action() } catch (error) {
    structureError.value = error.message
    if (error.status === 409 && error.code?.startsWith('directory_')) {
      publicationObstacle.value = error.message
      notify.error(error.message || 'Публикация заблокирована: проверьте связи каталога.')
    }
  }
}
async function assignHome() {
  if (!await confirmAction('Опубликовать эту страницу как главную по адресу /? Прежняя главная, если она есть, получит адрес по своему текущему slug. При изменении адресов опубликованных потомков операция будет отклонена.')) return
  await pageAction(setHomePage)
}
async function openServerPreview() {
  await pageAction(async () => { serverPreview.value = await getServerDraft(); await nextTick(); serverDialog.value.showModal() })
}
async function useServerVersion() {
  if (!await confirmAction('Текущая локальная версия будет экспортирована в JSON, затем заменена серверной. Продолжить?')) return
  exportPage()
  await pageAction(acceptServerDraft)
  serverDialog.value.close()
}
async function importLegacyDrafts() {
  if (!await confirmAction('Скопировать прежние общие черновики в текущую учётную запись? Исходные документы сохранятся.')) return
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
  if (page.value.cmsConflict) return 'На сервере другая версия — сравните черновики'
  if (saveState.value.status === 'saving') return 'Сохранение на сервере…'
  if (saveState.value.status === 'error') return saveState.value.operation === 'publish' ? 'Ошибка публикации страницы' : 'Ошибка сохранения на сервере'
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

const {
  selectedId, selectedBlock, selectionPath, lockSource, selectionLocked,
  catalogView, activeTextField, selectBlock, clearMissingSelection,
  canMoveSelected, onSettingsFocus, restoreHistory,
} = useBuilderSelection({ blocks, currentPageId, storageReady, travelHistory })
const catalogSelection = computed(() => catalogContext(blocks.value,selectedId.value))
const catalogPaletteParent = computed(() => {
  const at = catalogSelection.value
  if (!at.catalog) return null
  const selected = at.path.at(-1)
  return getLayoutDefinition(selected?.type) ? selected.id : at.path.at(-2)?.id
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
onMounted(() => {
  if (window.matchMedia('(max-width:900px)').matches) {
    navigatorVisible.value = false
    propertiesVisible.value = false
  }
})
const canvasExpanded = ref(false)
const showNavigator = computed(() => navigatorVisible.value && !canvasExpanded.value && !cleanPreview.value)
const showProperties = computed(() => propertiesVisible.value && !canvasExpanded.value && !cleanPreview.value)
const showStructure = computed(() => showNavigator.value && navigatorView.value === 'structure')
const extraActions = ref(null)
const blockSettings = ref(null)
const canvasInsert = ref(null)
const textToolbarTarget = shallowRef(null)
provide('builderTextToolbar', { target: textToolbarTarget, active: activeTextField })
const {
  scaleMode, canvasHost, previewScale, deviceMode, cleanPreview,
  previewFrame, previewUrl, previewWidth, previewHeight, sendPreviewState, scrollToSelectedBlock,
} = useBuilderPreview({ blocks, page, selectedId, catalogView, previewEmployeeId, onSelectBlock: selectBlock, openBlockPalette })

function selectFromTree(id) {
  selectBlock(id)
  scrollToSelectedBlock()
}
const notice = ref('')
useNotificationSource(notice, "info")
const { importInput, pendingImport, exportPage, importPage, confirmImport } = usePageImportExport({
  page, blocks, currentPageId, selectedId, structureError, notice, runCommand,
})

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
const showCanvasEdit = computed(() => Boolean(selectedBlock.value) && !showProperties.value)
const showCanvasActions = computed(() => Boolean(selectedBlock.value) && !showStructure.value &&
  (!lockSource.value || lockSource.value.id === selectedId.value))
watch(showProperties, () => { activeTextField.value = null })

async function editSelectedBlock(action) {
  canvasExpanded.value = false
  propertiesVisible.value = true
  await nextTick()
  await blockSettings.value?.openContent(action)
}

function runCommand(action) {
  try { const result = action(); structureError.value = ''; return result }
  catch (error) { structureError.value = error.message }
}

function openBlockPalette() {
  if (!storageReady.value || cleanPreview.value || !page.value) return
  activeTextField.value = null
  canvasInsert.value?.openMenu()
}

useBuilderShortcuts({ editing, cleanPreview, page, canUndo, canRedo, restoreHistory, openBlockPalette })

const newPageOpen = ref(false)
const newPageTitle = ref('')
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
const bulkMode = ref(false)
const bulkIds = ref([])
const bulkDialog = ref(null)
const eligibleIds = computed(() => selectableBlocks(blocks.value))
function exitBulk() { bulkMode.value = false; bulkIds.value = [] }
watch([currentPageId, editing], exitBulk)
watch(eligibleIds, ids => { bulkIds.value = bulkIds.value.filter(id => ids.includes(id)) })
function toggleBulk(id) { bulkIds.value = toggleSubtree(blocks.value, bulkIds.value, id) }
function confirmBulk() {
  if (!bulkIds.value.length || !storageReady.value) return
  runCommand(() => { blocks.value = removeSelectedBlocks(blocks.value, bulkIds.value) })
  if (structureError.value) { bulkDialog.value?.close(); return }
  bulkDialog.value?.close()
  exitBulk()
  clearMissingSelection()
  notice.value = 'Блоки удалены из черновика. Действие можно отменить.'
}
function removeBlock(id) {
  runCommand(() => removeDocumentBlock(id))
  clearMissingSelection()
}
function toggleVisibility(id) { runCommand(() => toggleDocumentVisibility(id)) }
function toggleLock(id) { runCommand(() => toggleDocumentLock(id)) }

</script>

<template>
  <section v-if="!editing" class="cms-pages" :inert="deleting">
    
    <header><h1>Страницы сайта</h1>
      <button class="editor-button editor-button--primary" :disabled="!listingReady || !storageReady" @click="createPage">Добавить страницу</button>
    </header>
    <label>Поиск по названию <input v-model="pageSearch" type="search" /></label>
    <p v-if="loadError" role="alert" class="cms-context-error">{{ loadError }}</p>
    <p v-if="storageError" role="alert" class="cms-context-error">{{ storageError }}</p>
    <p v-if="!listingReady" role="status">Загружаем страницы…</p>
    <p v-else-if="!filteredPages.length">Страницы не найдены.</p>
    <ul v-else ref="pageList"><li v-for="item in visiblePages" :key="item.id">
      <div><strong>{{ item.title }}</strong><small>{{ item.backendStore !== 'cms-v1' ? 'Черновик на этом устройстве' : item.publication?.is_active ? 'Есть опубликованная версия' : 'Без публикации' }}</small></div>
      <button class="editor-button" :disabled="!storageReady" @click="openPage(item)">Редактировать</button>
      <button class="editor-button" :disabled="!storageReady || !!item.cmsPending || saveState.status === 'saving'" @click="openProperties(item)">Свойства</button>
      <details name="page-actions" @focusout="!$event.currentTarget.contains($event.relatedTarget) && ($event.currentTarget.open = false)"><summary class="editor-button">Ещё</summary><div class="page-menu" @click="$event.currentTarget.parentElement.open = false">
        <button v-if="item.backendStore === 'cms-v1'" :disabled="!!item.cmsPending" @click="reviewPage(item)">Предпросмотр черновика</button>

        <button
          v-if="
            item.backendStore === 'cms-v1' &&
            item.permissions?.can_publish
          "
          class="editor-button"
          :disabled="!storageReady || !!item.cmsPending"
          @click="publishFromMenu(item)"
        >
          {{
            item.publication?.is_active
              ? 'Обновить публикацию'
              : 'Опубликовать'
          }}
        </button>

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

  <dialog
    ref="reviewDialog"
    class="cms-review"
    aria-labelledby="review-title"
    @cancel="reviewBusy && $event.preventDefault()"
  >
    <header>
      <h2 id="review-title">
        Предпросмотр черновика
      </h2>

      <button
        class="editor-button"
        :disabled="reviewBusy"
        @click="reviewDialog.close()"
      >
        Закрыть
      </button>
    </header>

    <p v-if="reviewBusy" role="status">
      Загружаем черновик с сервера…
    </p>

    <p v-if="reviewError" role="alert" class="cms-context-error">
      {{ reviewError }}
    </p>

    <template v-if="reviewed">

      <h3>{{ reviewed.draft.title }}</h3>
      <a :href="'/preview?saved=' + reviewed.id" target="_blank" rel="noopener">Открыть сохранённый черновик в новой вкладке</a>

      <p v-if="isDirty">
        На этом устройстве есть дополнительные
        правки. Они доступны в редакторе.
      </p>

      <p>
        Отображается сохранённая на сервере
        версия черновика.
      </p>

      <div class="review-actions">

        <button
          class="editor-button"
          :disabled="reviewBusy || !!page?.cmsPending"
          @click="refreshReview"
        >
          Обновить предпросмотр
        </button>

        <button
          class="editor-button"
          :disabled="reviewBusy"
          @click="reviewDialog.close(); editing = true"
        >
          Открыть редактор
        </button>
        <button v-if="reviewed.permissions?.can_publish" class="editor-button editor-button--primary" :disabled="reviewBusy || !!page?.cmsPending" @click="publishFromReview">Опубликовать сохранённый черновик</button>

      </div>


      <PageRenderer
        :blocks="toEditorBlocks(reviewed.draft.content)"
        :navigation-enabled="false"
      />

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
      <p v-if="propertyError" role="alert" class="cms-context-error">{{ propertyError }}</p>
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
  <div class="builder-page" :class="{ 'is-editing': editing }" v-show="editing">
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
        <p v-if="structureError" role="alert" class="cms-context-error">{{ structureError }}</p>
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
    
    <div v-if="page?.cmsConflict && editing" class="server-version-notice" role="status">
      <p>На сервере сохранена другая версия страницы. Сейчас показана локальная копия; ваши правки сохранены. Сравните версии перед продолжением.</p>
      <button type="button" class="editor-button" @click="openServerPreview">Сравнить с сервером</button>
    </div>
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
          <RouterLink :to="{ path: '/preview', query: { page: currentPageId, ...(previewEmployeeId ? { employeePreviewId: previewEmployeeId } : {}) } }" target="_blank" class="editor-button" @click="extraActions.open = false; extraActions.querySelector('summary').focus()">Предпросмотр в новой вкладке</RouterLink>
        </div>
      </details>
      <input ref="importInput" type="file" hidden accept=".json,application/json" @change="importPage" />
      <span class="draft-status" role="status" aria-live="polite">{{ saveLabel }}</span>
      <button type="button" class="editor-button editor-button--primary" :disabled="!page || saveState.status === 'saving'" @click="saveCurrentPage"><UIcon name="i-tabler-device-floppy" :size="16" mode="svg" aria-hidden="true" /> Сохранить черновик</button>
      </div>
    </header>

    <p v-if="saveState.error" role="alert" class="cms-context-error">{{ saveState.error }}. Локальное сохранение работает независимо; его состояние показано отдельно.</p>

    <p v-if="loadError" role="status">{{ loadError }}</p>
    <p v-if="storageError" role="alert" class="cms-context-error">{{ storageError }}</p>
    <p v-if="structureError" role="alert" class="cms-context-error">Не удалось выполнить действие: {{ structureError }}</p>
    <div class="builder-layout" :inert="!storageReady" :class="{ 'no-navigator': !showNavigator, 'no-properties': !showProperties }">
      <aside id="builder-navigator" v-show="showNavigator" class="sidebar navigator-sidebar" aria-label="Блоки страницы">
        <div class="navigator-switch" role="group" aria-label="Левая панель">
          <button class="editor-button editor-button--compact" type="button" :aria-pressed="navigatorView === 'structure'" @click="navigatorView = 'structure'"><UIcon name="i-tabler-sitemap" :size="15" mode="svg" aria-hidden="true" />Структура</button>
          <button class="editor-button editor-button--compact" type="button" :aria-pressed="navigatorView === 'library'" @click="navigatorView = 'library'"><UIcon name="i-tabler-books" :size="15" mode="svg" aria-hidden="true" />Библиотека</button>
        </div>
        <div v-show="navigatorView === 'structure'" class="navigator-content">
          <div class="bulk-toolbar">
            <button type="button" class="editor-button editor-button--compact" :aria-pressed="bulkMode" @click="bulkMode ? exitBulk() : bulkMode = true">{{ bulkMode ? 'Отменить выбор' : 'Выбрать блоки' }}</button>
            <template v-if="bulkMode">
              <button type="button" class="editor-button editor-button--compact" :disabled="!eligibleIds.length" @click="bulkIds = bulkIds.length === eligibleIds.length ? [] : [...eligibleIds]">{{ bulkIds.length === eligibleIds.length ? 'Снять выбор' : 'Выбрать все' }}</button>
              <button type="button" class="editor-button editor-button--compact" :disabled="!bulkIds.length" @click="bulkDialog?.showModal()">Удалить ({{ bulkIds.length }})</button>
            </template>
          </div>
          <dialog ref="bulkDialog" class="bulk-delete-dialog" @cancel="bulkDialog?.close()">
            <h2>Удалить выбранные блоки?</h2>
            <p>Выбрано: {{ bulkIds.length }}. Вложенные блоки также будут удалены из черновика. Действие можно отменить.</p>
            <div class="bulk-toolbar"><button autofocus type="button" class="editor-button" @click="bulkDialog?.close()">Отмена</button><button type="button" class="editor-button editor-button--primary" @click="confirmBulk">Удалить</button></div>
          </dialog>
          <BuilderTree :blocks="blocks" :selected-id="selectedId" :bulk-mode="bulkMode" :bulk-ids="bulkIds" :eligible-ids="eligibleIds" @bulk-toggle="toggleBulk" @select="selectFromTree" @move="moveBlockById" @duplicate="duplicateBlock" @visibility="toggleVisibility" @lock="toggleLock" @remove="removeBlock" />
        </div>
        <div v-show="navigatorView === 'library'" class="navigator-content">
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
      <p v-if="publicationObstacle" role="alert" class="cms-context-error">{{ publicationObstacle }}</p>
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
          <div class="frame-stage" :style="{width:`${VIEWPORTS[deviceMode] * previewScale}px`,height:`${previewHeight * previewScale}px`}">
          <iframe
            ref="previewFrame"
            class="page-preview-frame"
            :style="{ width: previewWidth, height:`${previewHeight}px`, transform:`scale(${previewScale})`, transformOrigin:'top left' }"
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
.review-actions {display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:16px 0}
.cms-review button:disabled {opacity:.5;cursor:default}
.cms-review::backdrop {background:rgb(49 59 72 / 42%)}

.cms-properties,.cms-pages { box-sizing:border-box;font:15px/1.45 var(--font-sans, Montserrat, Arial, sans-serif);color:var(--editor-ink);background:var(--editor-surface) }
.cms-properties *, .cms-pages * { box-sizing:border-box;min-width:0 }
.cms-pages { max-width:1100px;margin:20px auto;padding:0 clamp(12px,3vw,32px) }
.cms-pages header,.cms-pages footer,.cms-properties footer,.cms-properties nav { display:flex;align-items:center;gap:10px;flex-wrap:wrap }
.cms-pages header,.cms-pages footer { justify-content:space-between;margin:12px 0 }
.cms-pages footer { min-height:38px }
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
.navigator-sidebar { container-type: inline-size; }
#builder-navigator .navigator-switch .editor-button {
  padding: 6px 3px;
  gap: 4px;
  white-space: nowrap;
  font-size: 12px;
}
@media (hover: hover) and (pointer: fine) {
  #builder-navigator :deep(.compact-tree-control.editor-button) { min-height: 24px; padding: 0; }
}
@container (max-width: 222px) {
  .navigator-switch :deep(svg) { display: none; }
}
@container (max-width: 184px) {
  #builder-navigator .navigator-switch { grid-template-columns: 1fr; }
}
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
.selection-path { display:flex; align-items:center; gap:var(--editor-space-1); min-width:0; margin-bottom:var(--editor-space-2); padding:2px 0; overflow-x:auto; scrollbar-width:none; scrollbar-gutter:auto; }
.selection-path::-webkit-scrollbar { display:none; width:0; height:0; }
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

/* The document never scrolls while editing. Each work area owns its overflow. */
.builder-page.is-editing {
  display:flex; flex-direction:column; height:100%; min-height:0; overflow:hidden;
  padding:12px;
}
.builder-page.is-editing > :not(.builder-layout):not(dialog) { flex-shrink:0; }
.builder-page.is-editing > [role=status] { margin:2px 0; }
.builder-page.is-editing .builder-layout {
  flex:1 1 0; min-height:0; min-width:0; align-items:stretch;
  grid-template-rows:minmax(0,1fr);
}
.builder-page.is-editing .sidebar {
  position:static; top:auto; max-height:none; min-height:0;
  scrollbar-gutter:stable;
}
.builder-page.is-editing .navigator-sidebar { overflow:hidden; }
.builder-page.is-editing .navigator-content { overflow:auto; overscroll-behavior:contain; }
.builder-page.is-editing .settings-sidebar { overflow:auto; overscroll-behavior:contain; }
.builder-page.is-editing .workspace { display:flex; flex-direction:column; min-height:0; overflow:hidden; }
.builder-page.is-editing .workspace > :not(.page-canvas-scroll) { flex:none; }
.builder-page.is-editing .page-canvas-scroll { flex:1 1 0; min-height:0; overflow:auto; overscroll-behavior:contain; }
.builder-page.is-editing .canvas-tools { position:sticky; top:-10px; z-index:2; background:var(--editor-canvas); padding:4px 0; }
@media (min-width:901px) and (max-width:1100px) {
  .builder-page.is-editing .builder-layout {
    --navigator-width:180px; --properties-width:220px;
    grid-template-columns:var(--navigator-width) minmax(0,1fr) var(--properties-width);
    gap:8px;
  }
  .builder-page.is-editing .builder-layout.no-navigator { grid-template-columns:minmax(0,1fr) var(--properties-width); }
  .builder-page.is-editing .builder-layout.no-properties { grid-template-columns:var(--navigator-width) minmax(0,1fr); }
  .builder-page.is-editing .builder-layout.no-navigator.no-properties { grid-template-columns:minmax(0,1fr); }
  .builder-page.is-editing .builder-layout > :is(.sidebar,.workspace) { grid-area:auto; }
}
@media(max-width:900px) {
  .builder-page.is-editing .builder-layout { display:flex; flex-direction:column; gap:8px; overflow:auto; }
  .builder-page.is-editing .navigator-sidebar { flex:0 0 auto; min-height:180px; max-height:40dvh; }
  .builder-page.is-editing .workspace { flex:0 0 auto; min-height:360px; }
  .builder-page.is-editing .settings-sidebar { flex:0 0 auto; min-height:220px; max-height:50dvh; }
}

</style>

<style scoped>
.bulk-toolbar { display:flex; flex-wrap:wrap; gap:6px; padding:6px; }
.bulk-delete-dialog { margin:auto; max-width:min(440px,90vw); padding:24px; border:1px solid var(--editor-border); border-radius:12px; background:white; color:#26323e; }
.bulk-delete-dialog::backdrop { background:#18222c80; }
</style>
