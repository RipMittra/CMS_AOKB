import { watch, onScopeDispose } from 'vue'
import { openDraftDatabase, createDraftDatabase, unpackDraftMedia } from '../shared/localDraftDatabase.js'
import { draftValidationError, isValidPages } from './pageBuilderStorage.js'
import { clonePages, normalizePagesHero } from './pageBuilderDefaults.js'

import { cmsScope } from '../shared/cmsScope.js'
const changeKey = 'aokb-drafts-updated' + cmsScope()
const selectionKey = 'aokb-current-page' + cmsScope()

export function setupIndexedDraftStorage({ pages, currentPageId, selectPage, storageBlocked,
  storageReady, localSaveState, localRecoveryAvailable, onIssue = () => {} }, open = async () => createDraftDatabase(await openDraftDatabase())) {
  let database
  let revision = 0
  let initialized = false
  let applying = false
  let changedBeforeLoad = false
  let pending = false
  let timer
  let saving
  let disposed = false
  let recovering = false

  function state(status, savedAt = null) {
    if (localSaveState) localSaveState.value = { status, savedAt }
  }
  function issue(message, block = false) {
    if (block && storageBlocked) storageBlocked.value = true
    state('error')
    onIssue(message, block)
  }
  function restore(record, assets) {
    if (!record || !Number.isInteger(record.revision) || record.revision < 1) throw new Error('Некорректная версия локального черновика')
    const result = unpackDraftMedia(record.pages, assets)
    if (!isValidPages(result)) throw new Error('Некорректная структура локального черновика')
    return normalizePagesHero(clonePages(result))
  }
  function apply(value) {
    applying = true
    try {
      pages.value = value
      if (!value.some(page => page.id === currentPageId.value)) currentPageId.value = value[0]?.id ?? null
    } finally { applying = false }
  }
  function notify() {
    try { localStorage.setItem(changeKey, String(revision)) } catch { /* Data is already committed in IndexedDB. */ }
  }
  async function persist() {
    if (!database || storageBlocked?.value) return false
    while (pending) {
      pending = false
      const snapshot = JSON.parse(JSON.stringify(pages.value))
      const validationError = draftValidationError(snapshot)
      if (validationError) {
        pending = true
        issue(`Не удалось сохранить локальный черновик. ${validationError}`)
        return false
      }
      state('saving')
      try {
        revision = await database.save(snapshot, revision, revision === 0, recovering)
        recovering = false
        if (localRecoveryAvailable) localRecoveryAvailable.value = false
        state('saved', new Date().toISOString())
        onIssue('')
        notify()
      } catch (error) {
        pending = true
        issue(`Не удалось сохранить локальный черновик. ${error.message || 'Недостаточно места'}. Экспортируйте JSON или повторите локальное сохранение.`, recovering || error.code === 'DRAFT_CONFLICT')
        return false
      }
    }
    return true
  }
  async function flush() {
    clearTimeout(timer)
    await ready
    if (saving) return saving
    saving = persist().finally(() => { saving = null })
    return saving
  }
  const ready = (async () => {
    state('loading')
    try {
      database = await open()
      const stored = await database.read()
      if (stored.current) {
        if (changedBeforeLoad) throw new Error('Во время загрузки появились изменения. Экспортируйте их перед перезагрузкой.')
        try { apply(restore(stored.current, stored.assets)) }
        catch (error) {
          if (stored.previous) {
            apply(restore(stored.previous, stored.assets))
            if (Number.isInteger(stored.current.revision) && stored.current.revision >= 1) {
              revision = stored.current.revision
              if (localRecoveryAvailable) localRecoveryAvailable.value = true
            }
          }
          throw new Error(`Основной черновик повреждён. ${stored.previous ? 'Открыта предыдущая копия. ' : ''}${error.message}`)
        }
        try {
          const selectedId = localStorage.getItem(selectionKey)
          if (pages.value.some(page => page.id === selectedId)) currentPageId.value = selectedId
        } catch { /* The document remains readable when selection storage is unavailable. */ }
        revision = stored.current.revision
        if (storageBlocked) storageBlocked.value = false
        onIssue('')
        state('saved', stored.current.savedAt)
      } else if (!storageBlocked?.value) {
        pending = true
        await persist()
      } else state('error')
    } catch (error) {
      issue(`Не удалось открыть локальное хранилище. ${error.message}. Автозапись отключена для защиты данных.`, true)
    } finally {
      initialized = true
      if (storageReady) storageReady.value = true
    }
  })()

  const stopPages = watch(pages, () => {
    if (applying || disposed || storageBlocked?.value) return
    if (!initialized) { changedBeforeLoad = true; pending = true; return }
    pending = true
    state('pending')
    clearTimeout(timer)
    timer = setTimeout(flush, 200)
  }, { deep: true, flush: 'sync' })
  const stopSelection = watch(currentPageId, id => {
    if (!initialized || applying) return
    try { localStorage.setItem(selectionKey, id ?? '') } catch { /* Selection does not affect document durability. */ }
  }, { flush: 'sync' })

  async function onStorage(event) {
    if (event.key === selectionKey && event.newValue) { selectPage(event.newValue); return }
    if (event.key !== changeKey || !initialized || !database || storageBlocked?.value) return
    if (Number(event.newValue) <= revision) return
    if (pending || saving) {
      issue('Другая вкладка сохранила новую версию. Экспортируйте свои изменения и перезагрузите страницу.', true)
      return
    }
    try {
      const stored = await database.read()
      if (pending || saving || disposed) return
      apply(restore(stored.current, stored.assets))
      revision = stored.current.revision
      state('saved', stored.current.savedAt)
    } catch (error) { issue(`Не удалось синхронизировать черновик. ${error.message}`, true) }
  }
  function beforeUnload(event) {
    if (!pending && !saving) return
    event.preventDefault()
    event.returnValue = ''
  }
  window.addEventListener('storage', onStorage)
  window.addEventListener('beforeunload', beforeUnload)
  onScopeDispose(() => {
    disposed = true
    stopPages()
    stopSelection()
    clearTimeout(timer)
    window.removeEventListener('storage', onStorage)
    window.removeEventListener('beforeunload', beforeUnload)
    // Finish queued edits before closing the connection during client navigation.
    flush().finally(() => database?.close())
  })
  async function recover() {
    if (!localRecoveryAvailable?.value) return false
    recovering = true
    storageBlocked.value = false
    pending = true
    return flush()
  }
  return { ready, flush, recover }
}
