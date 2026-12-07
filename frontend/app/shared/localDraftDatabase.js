import { cmsScope } from './cmsScope.js'
const databaseName = 'aokb-builder-drafts' + cmsScope()
const mediaReference = '__aokbLocalMedia'

function requestValue(request) {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

function transactionDone(transaction) {
  return new Promise((resolve, reject) => {
    transaction.oncomplete = resolve
    transaction.onabort = () => reject(transaction.error || new Error('Запись черновика прервана'))
    transaction.onerror = () => {} // Abort supplies the final transaction result.
  })
}

export function openDraftDatabase(factory = globalThis.indexedDB, name = databaseName) {
  return new Promise((resolve, reject) => {
    if (!factory) return reject(new Error('IndexedDB недоступна в этом браузере'))
    const request = factory.open(name, 1)
    let blocked = false
    request.onupgradeneeded = () => {
      const database = request.result
      database.createObjectStore('documents')
      database.createObjectStore('media')
    }
    request.onblocked = () => {
      blocked = true
      reject(new Error('Закройте другие вкладки редактора и повторите загрузку'))
    }
    request.onerror = () => reject(request.error)
    request.onsuccess = () => {
      if (blocked) request.result.close()
      else resolve(request.result)
    }
  })
}

// References exist only on disk. Renderers, exports and the server API continue
// to receive the original portable data URLs.
export async function packDraftMedia(pages) {
  const assets = new Map()
  const identifiers = new Map()
  async function visit(value) {
    if (typeof value === 'string' && /^data:(image|video|audio)\//i.test(value)) {
      if (!identifiers.has(value)) {
        identifiers.set(value, crypto.subtle.digest('SHA-256', new TextEncoder().encode(value)).then(digest =>
          Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('')))
      }
      const id = await identifiers.get(value)
      if (!assets.has(id)) {
        assets.set(id, value)
      }
      return { [mediaReference]: id }
    }
    if (Array.isArray(value)) return Promise.all(value.map(visit))
    if (value && typeof value === 'object') {
      const entries = await Promise.all(Object.entries(value).map(async ([key, child]) => [key, await visit(child)]))
      return Object.fromEntries(entries)
    }
    return value
  }
  return { pages: await visit(pages), assets }
}

export function unpackDraftMedia(value, assets) {
  if (Array.isArray(value)) return value.map(item => unpackDraftMedia(item, assets))
  if (value && typeof value === 'object') {
    if (Object.keys(value).length === 1 && typeof value[mediaReference] === 'string') {
      if (!assets.has(value[mediaReference])) throw new Error('Изображение локального черновика отсутствует')
      return assets.get(value[mediaReference])
    }
    return Object.fromEntries(Object.entries(value).map(([key, child]) => [key, unpackDraftMedia(child, assets)]))
  }
  return value
}

export function createDraftDatabase(database) {
  database.onversionchange = () => database.close()
  return {
    async read() {
      const transaction = database.transaction(['documents', 'media'], 'readonly')
      const done = transactionDone(transaction)
      const documents = transaction.objectStore('documents')
      const media = transaction.objectStore('media')
      try {
        const [current, previous, keys, values] = await Promise.all([
          requestValue(documents.get('current')), requestValue(documents.get('previous')),
          requestValue(media.getAllKeys()), requestValue(media.getAll()),
        ])
        await done
        return { current, previous, assets: new Map(keys.map((key, index) => [key, values[index]])) }
      } catch (error) {
        await done.catch(() => {})
        throw error
      }
    },
    async save(pages, expectedRevision, migration = false, recovery = false) {
      const packed = await packDraftMedia(pages)
      const transaction = database.transaction(['documents', 'media'], 'readwrite')
      const done = transactionDone(transaction)
      const documents = transaction.objectStore('documents')
      let conflict = false
      documents.get('current').onsuccess = event => {
        const current = event.target.result
        if ((current?.revision ?? 0) !== expectedRevision) {
          conflict = true
          transaction.abort()
          return
        }
        const record = { revision: expectedRevision + 1, pages: packed.pages, savedAt: new Date().toISOString() }
        if (current) documents.put(current, recovery ? 'damaged' : 'previous')
        if (migration && !current) documents.put(record, 'migration')
        documents.put(record, 'current')
        for (const [id, data] of packed.assets) transaction.objectStore('media').put(data, id)
        documents.getAll().onsuccess = recordsEvent => {
          const retained = new Set()
          function collect(value) {
            if (!value || typeof value !== 'object') return
            if (typeof value[mediaReference] === 'string') retained.add(value[mediaReference])
            else Object.values(value).forEach(collect)
          }
          collect(recordsEvent.target.result)
          transaction.objectStore('media').openKeyCursor().onsuccess = cursorEvent => {
            const cursor = cursorEvent.target.result
            if (!cursor) return
            if (!retained.has(cursor.key)) transaction.objectStore('media').delete(cursor.key)
            cursor.continue()
          }
        }
      }
      try { await done }
      catch (error) {
        if (conflict) {
          const conflictError = new Error('Черновик изменён в другой вкладке. Экспортируйте свои изменения и перезагрузите страницу.')
          conflictError.code = 'DRAFT_CONFLICT'
          throw conflictError
        }
        throw error
      }
      return expectedRevision + 1
    },
    close() { database.close() },
  }
}
