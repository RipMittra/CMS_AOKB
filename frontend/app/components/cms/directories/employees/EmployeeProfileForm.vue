<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { apiRequest } from '../../../../api/index.js'
import { employeeUrl } from '../../../../shared/blocks/employees.js'

const props = defineProps({ pageId: Number })
const emit = defineEmits(['close', 'saved'])
const profile = ref(null)
const form = ref({ name: '', position: '', department: '', imageUrl: '', description: '' })
const baseline = ref(JSON.stringify(form.value))
const busy = ref(false)
const error = ref('')
const notice = ref('')
const pending = ref(null)
const newProfileId = crypto.randomUUID()
const dirty = computed(() => JSON.stringify(form.value) !== baseline.value)
const hasUnsaved = computed(() => dirty.value || Boolean(pending.value) || busy.value)
defineExpose({ hasUnsaved: () => hasUnsaved.value })

function cardBlock(document) {
  return document.blocks.find(block => block.type === 'employees' && !block.hidden
    && block.data?.items?.length === 1 && block.data.items[0].name?.trim())
}

function applyProfile(data) {
  const card = cardBlock(data.draft.content)?.data.items[0]
  if (!card || !/^\/specialists\/[^/]+\/$/.test(data.draft.draft_path)) {
    throw new Error('В этой странице не найден профиль сотрудника.')
  }
  profile.value = data
  for (const key of Object.keys(form.value)) form.value[key] = card[key] || ''
  baseline.value = JSON.stringify(form.value)
}

const createParent = {
  operation_id: crypto.randomUUID(), client_id: crypto.randomUUID(),
  title: 'Специалисты', slug: 'specialists',
}
async function specialistsParent() {
  const parents = await apiRequest('/cms/allowed-parents/')
  const existing = parents.find(row => row.path === '/specialists/')
  if (existing) return existing.id
  const result = await apiRequest('/cms/pages/', { method: 'POST', body: JSON.stringify(createParent) })
  return result.id
}

async function makeSaveRequest() {
  const name = form.value.name.trim()
  if (!name) throw new Error('Введите имя сотрудника.')
  if (form.value.imageUrl.trim() && !employeeUrl(form.value.imageUrl)) throw new Error('Проверьте ссылку на фотографию.')
  const content = profile.value ? JSON.parse(JSON.stringify(profile.value.draft.content)) : { schemaVersion: 2, blocks: [] }
  const fields = Object.fromEntries(Object.entries(form.value).map(([key, value]) => [key, value.trim()]))
  if (profile.value) {
    const block = cardBlock(content)
    block.data.items[0] = { ...block.data.items[0], ...fields }
    const heading = content.blocks.find(row => row.id === 'employee-profile-title' && row.type === 'heading')
    if (heading) heading.data.text = name
    return {
      endpoint: '/cms/pages/' + profile.value.id + '/', method: 'PATCH',
      body: { operation_id: crypto.randomUUID(), expected_revision: profile.value.draft_revision, changes: { title: name, content } },
    }
  }
  content.blocks = [
    { id: 'employee-profile-title', type: 'heading', data: { text: name, level: 'h1' }, style: {}, responsive: {} },
    { id: 'employee-profile-card', type: 'employees', data: { items: [{ id: newProfileId, ...fields }] }, style: {}, responsive: {} },
  ]
  return {
    endpoint: '/cms/pages/', method: 'POST',
    body: { operation_id: crypto.randomUUID(), client_id: newProfileId, title: name,
      slug: 'profile-' + newProfileId, parent: await specialistsParent(), content },
  }
}

async function run(action) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    if (!pending.value) pending.value = action === 'save' ? await makeSaveRequest() : {
      endpoint: '/cms/pages/' + profile.value.id + '/publish/', method: 'POST',
      body: { operation_id: crypto.randomUUID(), expected_revision: profile.value.draft_revision,
        expected_publication_version: profile.value.publication.version },
    }
    const { endpoint, method, body } = pending.value
    const result = await apiRequest(endpoint, { method, body: JSON.stringify(body) })
    pending.value = null
    applyProfile(result)
    notice.value = action === 'publish' ? 'Профиль опубликован. Его можно выбрать в услуге или на странице.' : 'Черновик сохранён.'
    emit('saved')
  } catch (failure) {
    error.value = failure.message
    if (failure.status && failure.status < 500 && ![401, 403].includes(failure.status)
      && failure.code !== 'operation_in_progress') pending.value = null
  } finally {
    busy.value = false
  }
}

function close() {
  if (!dirty.value || window.confirm('Закрыть профиль без сохранения изменений?')) emit('close')
}

function warnBeforeUnload(event) {
  if (hasUnsaved.value) { event.preventDefault(); event.returnValue = '' }
}

onMounted(async () => {
  window.addEventListener('beforeunload', warnBeforeUnload)
  if (!props.pageId) return
  busy.value = true
  try { applyProfile(await apiRequest('/cms/pages/' + props.pageId + '/')) }
  catch (failure) { error.value = failure.message }
  finally { busy.value = false }
})
onUnmounted(() => window.removeEventListener('beforeunload', warnBeforeUnload))
</script>

<template>
  <section class="employee-profile-form">
    <h2>{{ pageId ? 'Редактировать профиль' : 'Добавить сотрудника' }}</h2>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="notice" role="status">{{ notice }}</p>
    <form v-if="!pageId || profile" @submit.prevent="run('save')">
      <fieldset :disabled="busy || Boolean(pending)">
        <label>Имя сотрудника<input v-model="form.name" required maxlength="200" /></label>
        <label>Должность<input v-model="form.position" maxlength="500" /></label>
        <label>Отделение<input v-model="form.department" maxlength="500" /></label>
        <label>Ссылка на фотографию<input v-model="form.imageUrl" maxlength="2048" /></label>
        <label>О специалисте<textarea v-model="form.description" maxlength="10000" rows="4" /></label>
        <button type="submit" :disabled="!dirty">Сохранить черновик</button>
      </fieldset>
    </form>
    <button v-if="pending" type="button" :disabled="busy" @click="run(pending.endpoint.endsWith('/publish/') ? 'publish' : 'save')">Повторить запрос</button>
    <template v-if="profile">
      <button type="button" :disabled="hasUnsaved || !profile.status.has_unpublished_changes && profile.publication.is_active" @click="run('publish')">
        {{ profile.publication.is_active ? 'Обновить на сайте' : 'Опубликовать профиль' }}
      </button>
      <a v-if="profile.publication.is_active" :href="profile.publication.path" target="_blank" rel="noopener">Открыть на сайте</a>
    </template>
    <button type="button" :disabled="busy || Boolean(pending)" @click="close">К списку сотрудников</button>
  </section>
</template>

<style scoped>
.employee-profile-form{margin:20px 0;max-width:680px}
fieldset,label{display:grid;gap:6px}fieldset{gap:12px;border:0;padding:0}
input,textarea,button{padding:9px 12px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;background:white;color:inherit;font:inherit}
button,a{margin:8px 12px 0 0}fieldset button{justify-self:start}
button:disabled{opacity:.55}
</style>
