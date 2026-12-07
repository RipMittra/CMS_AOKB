import test from 'node:test'
import assert from 'node:assert/strict'
import { effectScope, ref } from 'vue'
import { packDraftMedia, unpackDraftMedia } from '../app/shared/localDraftDatabase.js'
import { setupIndexedDraftStorage } from '../app/stores/pageBuilderIndexedStorage.js'

const page = title => [{ id: 'home', title, blocks: [] }]

function session(t, database) {
  const oldWindow = globalThis.window
  const oldStorage = globalThis.localStorage
  const listeners = new Map()
  globalThis.window = {
    addEventListener(name, callback) { listeners.set(name, callback) },
    removeEventListener(name) { listeners.delete(name) },
  }
  globalThis.localStorage = { setItem() {} }
  const scope = effectScope()
  const pages = ref(page('Начальная'))
  const currentPageId = ref('home')
  const storageBlocked = ref(false)
  const storageReady = ref(false)
  const localSaveState = ref({})
  const localRecoveryAvailable = ref(false)
  const issues = []
  let actions
  scope.run(() => {
    actions = setupIndexedDraftStorage({ pages, currentPageId, selectPage() {},
      storageBlocked, storageReady, localSaveState, localRecoveryAvailable, onIssue: message => issues.push(message) }, async () => database)
  })
  t.after(async () => {
    await actions.flush()
    scope.stop()
    globalThis.window = oldWindow
    globalThis.localStorage = oldStorage
  })
  return { pages, currentPageId, actions, storageBlocked, storageReady, localSaveState, localRecoveryAvailable, issues, listeners }
}

test('large embedded images are deduplicated and round trip without changing the source', async () => {
  const image = 'data:image/png;base64,' + 'A'.repeat(1_500_000)
  const source = [{ image, slides: [{ image }], remote: 'https://example.org/image.png' }]
  const packed = await packDraftMedia(source)
  assert.equal(packed.assets.size, 1)
  assert.ok(JSON.stringify(packed.pages).length < 400)
  assert.deepEqual(unpackDraftMedia(packed.pages, packed.assets), source)
  assert.equal(source[0].image, image)
  assert.throws(() => unpackDraftMedia(packed.pages, new Map()), /отсутствует/)
})

test('durable draft replaces defaults before storage becomes ready', async t => {
  let writes = 0
  const s = session(t, {
    async read() { return { current: { revision: 7, pages: page('Сохранённая') }, assets: new Map() } },
    async save() { writes++; return 8 }, close() {},
  })
  assert.equal(s.storageReady.value, false)
  await s.actions.ready
  assert.equal(s.pages.value[0].title, 'Сохранённая')
  assert.equal(s.storageReady.value, true)
  assert.equal(writes, 0)
})

test('initial migration failure keeps the source in memory and permits a successful retry', async t => {
  let quota = true
  const writes = []
  const s = session(t, {
    async read() { return { assets: new Map() } },
    async save(pages, revision, migration) {
      if (quota) throw new Error('QuotaExceededError')
      writes.push({ pages, revision, migration })
      return revision + 1
    }, close() {},
  })
  await s.actions.ready
  assert.equal(s.pages.value[0].title, 'Начальная')
  assert.equal(s.localSaveState.value.status, 'error')
  quota = false
  assert.equal(await s.actions.flush(), true)
  assert.equal(writes[0].migration, true)
  assert.equal(s.localSaveState.value.status, 'saved')
})

test('selection is restored after durable pages unavailable in the legacy snapshot arrive', async t => {
  const s = session(t, {
    async read() { return { current: { revision: 4, pages: [...page('Главная'), { id: 'new', title: 'Новая', blocks: [] }] }, assets: new Map() } },
    async save() { throw new Error('Unexpected write') }, close() {},
  })
  globalThis.localStorage.getItem = () => 'new'
  await s.actions.ready
  assert.equal(s.currentPageId.value, 'new')
})

test('edits during an in-flight write are committed after the frozen first snapshot', async t => {
  let release
  let began
  const started = new Promise(resolve => { began = resolve })
  const gate = new Promise(resolve => { release = resolve })
  const writes = []
  const s = session(t, {
    async read() { return { current: { revision: 1, pages: page('Сохранённая') }, assets: new Map() } },
    async save(snapshot, revision) {
      writes.push(snapshot)
      if (writes.length === 1) { began(); await gate }
      return revision + 1
    }, close() {},
  })
  await s.actions.ready
  s.pages.value[0].title = 'Первая правка'
  const saving = s.actions.flush()
  await started
  s.pages.value[0].title = 'Вторая правка'
  release()
  await saving
  assert.deepEqual(writes.map(snapshot => snapshot[0].title), ['Первая правка', 'Вторая правка'])
})

test('a damaged durable draft opens the previous snapshot and blocks overwriting evidence', async t => {
  let writes = 0
  const s = session(t, {
    async read() { return { current: { revision: 3, pages: [{ broken: true }] },
      previous: { revision: 2, pages: page('Резервная') }, assets: new Map() } },
    async save() { writes++; return 4 }, close() {},
  })
  await s.actions.ready
  assert.equal(s.pages.value[0].title, 'Резервная')
  assert.equal(s.storageBlocked.value, true)
  s.pages.value[0].title = 'Восстановление'
  await s.actions.flush()
  assert.equal(writes, 0)
})

test('remote notification does not replace unsaved local edits', async t => {
  const s = session(t, {
    async read() { return { current: { revision: 1, pages: page('Сохранённая') }, assets: new Map() } },
    async save() { throw new Error('Unexpected write') }, close() {},
  })
  await s.actions.ready
  s.pages.value[0].title = 'Моя правка'
  await s.listeners.get('storage')({ key: 'aokb-drafts-updated', newValue: '2' })
  assert.equal(s.pages.value[0].title, 'Моя правка')
  assert.equal(s.storageBlocked.value, true)
})

test('explicit recovery saves the readable copy with the damaged revision and recovery flag', async t => {
  const writes = []
  const s = session(t, {
    async read() { return { current: { revision: 3, pages: [{ broken: true }] },
      previous: { revision: 2, pages: page('Резервная') }, assets: new Map() } },
    async save(pages, revision, migration, recovery) { writes.push({ pages, revision, migration, recovery }); return 4 },
    close() {},
  })
  await s.actions.ready
  assert.equal(s.localRecoveryAvailable.value, true)
  assert.equal(await s.actions.recover(), true)
  assert.deepEqual(writes[0], { pages: page('Резервная'), revision: 3, migration: false, recovery: true })
  assert.equal(s.storageBlocked.value, false)
  assert.equal(s.localRecoveryAvailable.value, false)
})
