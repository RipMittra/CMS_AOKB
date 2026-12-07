import { test } from 'node:test'
import assert from 'node:assert/strict'
import { ref } from 'vue'
import { documentFingerprint, mergeRemotePages } from '../app/shared/pagePersistence.js'
import { createPageBackendActions } from '../app/stores/pageBuilderBackend.js'

const page = () => ({ id: 'home', slug: 'home', title: 'Главная', blocks: [] })
const saved = () => { const p = page(); p.backendId = 1; p.syncedFingerprint = documentFingerprint(p); return p }
const remote = () => ({ ...saved(), title: 'С сервера' })

test('empty server response preserves local drafts', () => {
  const local = page()
  assert.deepEqual(mergeRemotePages([local], []), [local])
})

test('SQLite identifiers do not match unrelated PostgreSQL records', () => {
  const local = { ...page(), backendId:1 }
  const remote = { id:'other', slug:'other', title:'Другая', blocks:[], backendId:1, backendStore:'postgres-v1' }
  assert.equal(mergeRemotePages([local],[remote]).length, 2)
})

test('legacy and dirty drafts survive remote refresh with backend identity attached', () => {
  for (const local of [page(), { ...saved(), title: 'Мои изменения' }]) {
    const result = mergeRemotePages([local], [remote()])
    assert.equal(result.length, 1)
    assert.equal(result[0].title, local.title)
    assert.equal(result[0].backendId, 1)
  }
})

test('clean pages refresh, preserving local identity; new server pages append', () => {
  const local = { ...saved(), id: 'local-id' }
  assert.equal(mergeRemotePages([local], [remote()])[0].title, 'С сервера')
  assert.equal(mergeRemotePages([local], [remote()])[0].id, 'local-id')
  assert.equal(mergeRemotePages([], [remote()]).length, 1)
})

function setup(api, initial = [page()]) {
  const pages = ref(initial)
  const actions = createPageBackendActions({ pages, currentPageId: ref('home'), normalizePagesHero: x => x }, api)
  return { pages, ...actions }
}

test('save freezes payload, coalesces concurrent requests and keeps edits during save dirty', async () => {
  let complete, payload, calls = 0
  const state = setup({ createBackendPage: data => {
    calls++; payload = data
    return new Promise(resolve => { complete = resolve })
  } })
  const pending = state.savePageToBackend('home')
  assert.equal(state.savePageToBackend('home'), pending)
  state.pages.value[0].blocks.push({ id: 'new', type: 'text' })
  assert.equal(payload.content.blocks.length, 0)
  assert.equal(payload.content.schemaVersion, 2)
  assert.equal(state.saveStates.value.home.status, 'saving')
  complete({ id: 1, slug: 'home', is_published: false })
  await pending
  assert.equal(calls, 1)
  assert.notEqual(documentFingerprint(state.pages.value[0]), state.pages.value[0].syncedFingerprint)
})

test('failed save keeps document and permits retry; success baseline survives reload JSON', async () => {
  let fail = true
  const state = setup({ createBackendPage: async () => {
    if (fail) throw new Error('Сервер недоступен')
    return { id: 1, slug: 'home', is_published: false }
  } })
  await assert.rejects(state.savePageToBackend('home'), /Сервер недоступен/)
  assert.equal(state.pages.value.length, 1)
  assert.equal(state.saveStates.value.home.status, 'error')
  fail = false
  await state.savePageToBackend('home')
  const restored = JSON.parse(JSON.stringify(state.pages.value[0]))
  assert.equal(documentFingerprint(restored), restored.syncedFingerprint)
  assert.equal(state.saveStates.value.home.status, 'saved')
})

test('edits made during pending load survive when server responds', async () => {
  let complete
  const state = setup({ getPages: () => new Promise(resolve => { complete = resolve }) }, [saved()])
  const pending = state.loadPagesFromBackend()
  state.pages.value[0].title = 'Редактирование во время загрузки'
  complete([{ id: 1, slug: 'home', title: 'Старая версия', content: { blocks: [] } }])
  await pending
  assert.equal(state.pages.value[0].title, 'Редактирование во время загрузки')
})

test('malformed success response does not mark draft saved', async () => {
  const state = setup({ createBackendPage: async () => ({}) })
  await assert.rejects(state.savePageToBackend('home'), /некорректное подтверждение/)
  assert.equal(state.saveStates.value.home.status, 'error')
  assert.equal(state.pages.value[0].syncedFingerprint, undefined)
})
