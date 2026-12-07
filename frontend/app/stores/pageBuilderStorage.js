import { watch, onScopeDispose } from 'vue'
import { writeDocument } from '../shared/pageDocument.js'
import { initialPages, clonePages, copyBlocks, normalizePagesHero } from './pageBuilderDefaults.js'
import { setupIndexedDraftStorage } from './pageBuilderIndexedStorage.js'

import { cmsScope } from '../shared/cmsScope.js'
const storageKey = 'aokb-pages-v1' + cmsScope()
const legacyStorageKey = 'aokb-page-builder' + cmsScope()
const currentPageStorageKey = 'aokb-current-page' + cmsScope()

function isValidPage(page) {
  return (
    page &&
    typeof page.id === 'string' &&
    typeof page.title === 'string' &&
    Array.isArray(page.blocks)
  )
}

function isValidBlock(block) {
  return (
    block &&
    typeof block.id === 'string' &&
    typeof block.type === 'string' &&
    (block.name == null || typeof block.name === 'string') &&
    block.settings !== null &&
    typeof block.settings === 'object' &&
    !Array.isArray(block.settings)
  )
}

export function isValidPages(value) {
  return draftValidationError(value) === ''
}

export function draftValidationError(value) {
  if (!Array.isArray(value)) return 'Некорректный список страниц.'
  for (const page of value) {
    const title = page?.title || 'Без названия'
    if (!isValidPage(page) || !page.blocks.every(isValidBlock)) return `«${title}»: некорректная структура страницы или блока.`
    try { writeDocument(page.blocks) }
    catch (error) { return `«${title}»: ${error.message}` }
  }
  return ''
}


// --------------------------------------------------
// Загрузка и миграция localStorage
// --------------------------------------------------

export function loadPages(onIssue = () => {}) {
  if (typeof window === 'undefined') {
    return []
  }

  try {
    const savedPages = localStorage.getItem(storageKey)

    if (savedPages !== null) {
      try { if (!globalThis.indexedDB && localStorage.getItem(`${storageKey}-backup-before-v2`) === null) {
        localStorage.setItem(`${storageKey}-backup-before-v2`, savedPages)
      } } catch { onIssue('Не удалось создать резервную копию. Чтение черновика продолжается.', false) }
      const parsed = JSON.parse(savedPages)

      if (isValidPages(parsed)) {
        return normalizePagesHero(clonePages(parsed))
      }
      onIssue('Локальный черновик повреждён. Автозапись отключена, исходные данные сохранены для восстановления.', true)
    }

    // Перенос данных из старой версии конструктора.
    const oldData = localStorage.getItem(legacyStorageKey)

    if (oldData !== null) {
      const oldBlocks = JSON.parse(oldData)

      if (
        Array.isArray(oldBlocks) &&
        oldBlocks.every(isValidBlock)
      ) {
        const migratedPages = [
          {
            ...initialPages[0],
            blocks: copyBlocks(oldBlocks),
          },
        ]

        return normalizePagesHero(migratedPages)
      }
    }
  } catch (error) {
    onIssue('Не удалось прочитать локальный черновик. Автозапись отключена для защиты данных.', true)
    console.error('Не удалось загрузить страницы:', error)
  }

  return []
}

export function loadCurrentPageId(pagesList) {
  if (typeof window === 'undefined') {
    return 'home'
  }

  try {
    const savedId = localStorage.getItem(currentPageStorageKey)

    if (
      savedId &&
      pagesList.some((page) => page.id === savedId)
    ) {
      return savedId
    }
  } catch (error) {
    console.error(
      'Не удалось загрузить выбранную страницу:',
      error,
    )
  }

  return 'home'
}


export function setupPageBuilderStorage(options) {
  if (typeof window !== 'undefined' && globalThis.indexedDB) return setupIndexedDraftStorage(options)
  setupLegacyStorage(options)
  if (options.storageReady) options.storageReady.value = true
  if (options.localSaveState) options.localSaveState.value = { status: 'fallback', savedAt: null }
  return { ready: Promise.resolve(), flush: async () => true }
}

function setupLegacyStorage({ pages, currentPageId, selectPage, storageBlocked, onIssue = () => {} }) {
    // Сохранение страниц в localStorage.
    // flush: 'sync' позволяет не сохранять повторно
    // данные, пришедшие из другой вкладки.
    let applyingStorageUpdate = false

    watch(
      pages,
      (value) => {
        if (applyingStorageUpdate || storageBlocked?.value) {
          return
        }

        if (typeof window === 'undefined') {
          return
        }

        try {
          localStorage.setItem(
            storageKey,
            JSON.stringify(value),
          )
        } catch (error) {
          onIssue('Локальное сохранение недоступно. Сохраните страницу на сервер или экспортируйте JSON.')
          console.error(
            'Не удалось сохранить страницы:',
            error,
          )
        }
      },
      {
        deep: true,
        flush: 'sync',
        immediate: true,
      },
    )

    // Сохранение выбранной страницы.
    watch(
      currentPageId,
      (id) => {
        if (typeof window === 'undefined') {
          return
        }

        try {
          localStorage.setItem(currentPageStorageKey, id)
        } catch (error) {
          console.error(
            'Не удалось сохранить выбранную страницу:',
            error,
          )
        }
      },
      {
        flush: 'sync',
        immediate: true,
      },
    )

    // Синхронизация с другими вкладками браузера.
    function handleStorage(event) {
      if (event.key === storageKey && event.newValue !== null) {
        try {
          const parsed = JSON.parse(event.newValue)

          if (isValidPages(parsed)) {
            applyingStorageUpdate = true

            try {
              pages.value = normalizePagesHero(
                clonePages(parsed),
              )

              // Если выбранной страницы больше нет,
              // переключаемся на первую доступную.
              if (
                !pages.value.some(
                  (page) => page.id === currentPageId.value,
                )
              ) {
                currentPageId.value =
                  pages.value[0]?.id ?? 'home'
              }
            } finally {
              applyingStorageUpdate = false
            }
          }
        } catch (error) {
          console.error(
            'Не удалось синхронизировать страницы:',
            error,
          )
        }
      }

      if (
        event.key === currentPageStorageKey &&
        event.newValue !== null
      ) {
        selectPage(event.newValue)
      }
    }

    if (typeof window !== 'undefined') {
      window.addEventListener('storage', handleStorage)

      onScopeDispose(() => {
        window.removeEventListener('storage', handleStorage)
      })
    }

}
