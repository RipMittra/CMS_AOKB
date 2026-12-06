import {
  getPages,
  createPage as createBackendPage,
  updatePage as updateBackendPage,
  publishPage as publishBackendPage,
  unpublishPage as unpublishBackendPage,
} from '../api/pages.js'
import { ref } from 'vue'
import { validateBlockTree } from '../shared/blocks/tree.js'
import { toEditorBlocks, writeDocument } from '../shared/pageDocument.js'
import { documentFingerprint, mergeRemotePages } from '../shared/pagePersistence.js'

// Преобразование страницы Backend в формат конструктора.
function mapBackendPage(page) {
  const mapped = {
    id: page.slug,
    backendId: page.id,
    backendStore: 'postgres-v1',
    slug: page.slug,
    title: page.title,
    blocks: toEditorBlocks(page.content ?? {blocks:[]}),
    isPublished: page.is_published,
  }
  mapped.syncedFingerprint = documentFingerprint(mapped)
  return mapped
}

// Преобразование страницы конструктора в формат Backend.
function mapPageToBackend(page) {
  return {
    title: page.title,
    slug: page.slug || page.id,
    content: writeDocument(page.blocks),
  }
}

// Действия Django изолированы от локальных операций конструктора.
export function createPageBackendActions({ pages, currentPageId, normalizePagesHero }, api = {
  getPages, createBackendPage, updateBackendPage, publishBackendPage, unpublishBackendPage,
}) {
  const saveStates = ref({})
  const loadError = ref('')
  const pendingSaves = new Map()
    // Загрузка страниц из Django Backend.
async function loadPagesFromBackend() {
  try {
    loadError.value = ''
    const backendPages = await api.getPages()

    if (!Array.isArray(backendPages)) {
      throw new Error('Backend вернул некорректный список страниц')
    }
    for (const page of backendPages) {
      const validation = validateBlockTree(toEditorBlocks(page.content ?? {blocks:[]}))
      if (!validation.valid) throw new Error(`Некорректная страница сервера: ${validation.errors.join('; ')}`)
    }

    const mappedPages = normalizePagesHero(
      backendPages
        .filter((page) => page.title && page.slug)
        .map(mapBackendPage),
    )

    {
      pages.value = mergeRemotePages(pages.value, mappedPages)

      if (
        !pages.value.some(
          (page) => page.id === currentPageId.value,
        )
      ) {
        currentPageId.value = pages.value[0]?.id ?? null
      }
    }

    return true
  } catch (error) {
    loadError.value = `Не удалось загрузить страницы с сервера. Локальные черновики сохранены. ${error.message}`
    console.error('Не удалось загрузить страницы из Django:', error)
    return false
  }
}

// Сохранение страницы в Django Backend.
function savePageToBackend(pageId) {
  if (pendingSaves.has(pageId)) return pendingSaves.get(pageId)
  const operation = performSave(pageId).finally(() => pendingSaves.delete(pageId))
  pendingSaves.set(pageId, operation)
  return operation
}

async function performSave(pageId) {
  const page = pages.value.find(
    (item) => item.id === pageId,
  )

  if (!page) {
    throw new Error('Страница не найдена')
  }

  // Freeze the request. Editing can continue while the request is in flight.
  saveStates.value[pageId] = { status: 'saving', error: '' }

  try {
  const data = JSON.parse(JSON.stringify(mapPageToBackend(page)))
  const sentFingerprint = documentFingerprint(page)
  let savedPage

  if (page.backendId && page.backendStore === 'postgres-v1') {
    savedPage = await api.updateBackendPage(
      page.backendId,
      data,
    )
  } else {
    savedPage = await api.createBackendPage(data)
  }

  if (!savedPage || !Number.isInteger(savedPage.id) || typeof savedPage.slug !== 'string' || !savedPage.slug) {
    throw new Error('Сервер вернул некорректное подтверждение сохранения')
  }
  // A reload/merge may have replaced the object while awaiting the response.
  const target = pages.value.find(item => item.id === pageId)
  if (target) {
    target.backendId = savedPage.id
    target.backendStore = 'postgres-v1'
    target.slug = savedPage.slug
    target.isPublished = savedPage.is_published
    target.syncedFingerprint = sentFingerprint
  }
  saveStates.value[pageId] = { status: 'saved', error: '' }

  return savedPage
  } catch (error) {
    saveStates.value[pageId] = { status: 'error', error: error.message || 'Не удалось сохранить страницу' }
    throw error
  }
}

// Публикация страницы.
async function publishPageInBackend(pageId) {
  const page = pages.value.find(
    (item) => item.id === pageId,
  )

  if (!page) {
    throw new Error('Страница не найдена')
  }

  // Всегда сохраняем черновик перед публикацией.
  await savePageToBackend(pageId)

  const result = await api.publishBackendPage(page.backendId)

  page.isPublished = true

  return result
}

// Снятие страницы с публикации.
async function unpublishPageInBackend(pageId) {
  const page = pages.value.find(
    (item) => item.id === pageId,
  )

  if (!page || !page.backendId) {
    throw new Error('Страница не найдена в Backend')
  }

  const result = await api.unpublishBackendPage(page.backendId)

  page.isPublished = false

  return result
}

  return {
    saveStates,
    loadError,
    loadPagesFromBackend,
    savePageToBackend,
    publishPageInBackend,
    unpublishPageInBackend,
  }
}
