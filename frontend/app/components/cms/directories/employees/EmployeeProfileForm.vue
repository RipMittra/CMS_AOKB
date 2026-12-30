<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { useConfirmDialog } from "~/composables/useConfirmDialog.js"
const { ask: confirmAction } = useConfirmDialog()
import { useNotificationSource } from "~/composables/useNotifications.js"
import { createUuid } from '../../../../shared/cryptoCompat.js'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { apiRequest } from '../../../../api/index.js'
import { employeeUrl } from '../../../../shared/blocks/employees.js'
import PageRenderer from '../../../rendering/PageRenderer.vue'
import { toEditorBlocks } from '../../../../shared/pageDocument.js'
import RichTextEditor from '../../../ui/RichTextEditor.vue'
import MediaPicker from '../../../builder/settings/MediaPicker.vue'

const props = defineProps({ pageId: Number })
const emit = defineEmits(['close', 'saved'])
const profile = ref(null)
const form = ref({ name: '', position: '', department: '', imageUrl: '', description: '', biographyHtml: '', experience: '', education: '', accreditation: '', qualification: '' })
const units = ref({})
const unitIds = ref([])
const snapshot = () => JSON.stringify([form.value, unitIds.value])
const baseline = ref(snapshot())
function selectUnits(ids) {
  unitIds.value = ids
  if (ids.length) form.value.department = ids.map(id => units.value[id]).join('; ')
}
const busy = ref(false)
const error = ref('')
useTransportErrorSource(error)
const notice = ref('')
useNotificationSource(notice, "info")
const pending = ref(null)
const preview = ref(false)
const newProfileId = createUuid()
const dirty = computed(() => snapshot() !== baseline.value)
const hasUnsaved = computed(() => dirty.value || Boolean(pending.value) || busy.value)
defineExpose({ hasUnsaved: () => hasUnsaved.value })

function applyProfile(data) {
  profile.value = data
  for (const key of Object.keys(form.value)) form.value[key] = data.fields[key] || ''
  unitIds.value = data.unitIds || []
  baseline.value = snapshot()
}

async function makeSaveRequest() {
  if (!form.value.name.trim()) throw new Error('Введите имя сотрудника.')
  if (form.value.imageUrl.trim() && !employeeUrl(form.value.imageUrl)) throw new Error('Проверьте ссылку на фотографию.')
  const fields = Object.fromEntries(Object.entries(form.value).map(([key, value]) => [key, value.trim()]))
  return profile.value ? {
    endpoint: '/cms/employees/' + profile.value.id + '/', method: 'PATCH',
    body: { operation_id: createUuid(), expected_revision: profile.value.draft_revision, fields, unitIds: unitIds.value },
  } : {
    endpoint: '/cms/employees/', method: 'POST',
    body: { operation_id: createUuid(), client_id: newProfileId, fields, unitIds: unitIds.value },
  }
}

async function run(action) {
  if (busy.value) return
  if (action === 'unpublish' && !pending.value && !await confirmAction('Снять профиль с сайта? Он исчезнет из общего списка и связанных карточек услуг и подразделений. Черновик и ручные карточки сохранятся.')) return
  if (action === 'delete' && !pending.value && !await confirmAction('Удалить сотрудника из справочника? Профиль исчезнет с сайта и из связанных карточек. Это действие нельзя отменить в редакторе.')) return
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    if (!pending.value) pending.value = action === 'save' ? await makeSaveRequest() : {
      endpoint: '/cms/employees/' + profile.value.id + '/' + action + '/', method: 'POST',
      body: { operation_id: createUuid(), ...(action === 'unpublish' ? {} : { expected_revision: profile.value.draft_revision }),
        expected_publication_version: profile.value.publication.version },
    }
    const { endpoint, method, body } = pending.value
    const result = await apiRequest(endpoint, { method, body: JSON.stringify(body) })
    pending.value = null
    if (action !== 'delete') applyProfile(result)
    notice.value = action === 'unpublish' ? 'Профиль снят с сайта и из связанных карточек. Черновик сохранён.' : action === 'publish' ? 'Профиль опубликован. Его сведения обновлены в общем списке и связанных карточках услуг и подразделений.' : 'Черновик сохранён. Публичный профиль и связанные карточки не изменились.'
    emit('saved')
    if (action === 'delete') emit('close')
  } catch (failure) {
    error.value = failure.message
    if (failure.status && failure.status < 500 && ![401, 403].includes(failure.status)
      && failure.code !== 'operation_in_progress') pending.value = null
  } finally {
    busy.value = false
  }
}

async function close() {
  if (!dirty.value || await confirmAction('Закрыть профиль без сохранения изменений?')) emit('close')
}

function warnBeforeUnload(event) {
  if (hasUnsaved.value) { event.preventDefault(); event.returnValue = '' }
}

onMounted(async () => {
  window.addEventListener('beforeunload', warnBeforeUnload)
  busy.value = true
  try {
    if (props.pageId) applyProfile(await apiRequest('/cms/employees/' + props.pageId + '/'))
    units.value = (await apiRequest('/cms/employee-directory/?management=true')).units || {}
  }
  catch (failure) { error.value = failure.message }
  finally { busy.value = false }
})
onUnmounted(() => window.removeEventListener('beforeunload', warnBeforeUnload))
</script>

<template>
  <section class="employee-profile-form">
    <h2>{{ pageId ? 'Редактировать профиль' : 'Добавить сотрудника' }}</h2>
    <p v-if="error" role="alert" class="cms-context-error">{{ error }}</p>

    <form v-if="!pageId || profile" @submit.prevent="run('save')">
      <div class="cms-action-bar">
        <button type="submit" class="editor-button editor-button--primary" :disabled="!dirty || busy || Boolean(pending)">Сохранить черновик</button>
        <button v-if="profile" class="editor-button" type="button" :disabled="hasUnsaved || !profile.status.has_unpublished_changes && profile.publication.is_active" @click="run('publish')">
        {{ profile.publication.is_active ? 'Обновить на сайте' : 'Опубликовать профиль' }}
      </button>
        <button v-if="profile" class="editor-button" type="button" :disabled="hasUnsaved" @click="preview = !preview">{{ preview ? 'Закрыть предпросмотр' : 'Посмотреть сохранённый профиль' }}</button>
        <button class="editor-button" type="button" :disabled="busy || Boolean(pending)" @click="close">К списку сотрудников</button>
      </div>
      <div v-if="preview && profile" class="profile-preview"><PageRenderer :blocks="toEditorBlocks(profile.draft.content)" /></div>
      <fieldset v-show="!preview" :disabled="busy || Boolean(pending)">
        <label>Имя сотрудника<input v-model="form.name" required maxlength="200" /></label>
        <label>Должность<input v-model="form.position" maxlength="500" /></label>
        <label>Подразделение<input v-model="form.department" :readonly="!!unitIds.length" maxlength="500" /></label>
        <details v-if="Object.keys(units).length || unitIds.length">
          <summary>Выбрать подразделения из справочника ({{ unitIds.length }})</summary>
          <p>Можно выбрать несколько подразделений. Если снять все отметки, название можно будет изменить вручную.</p>
          <label v-for="(title, id) in units" :key="id" class="unit-option">
            <input type="checkbox" :checked="unitIds.includes(id)"
              @change="selectUnits($event.target.checked ? [...unitIds, id] : unitIds.filter(item => item !== id))" />
            {{ title }}
          </label>
          <button v-if="unitIds.length" type="button" @click="selectUnits([])">Снять все отметки</button>
        </details>
        <label>Ссылка на фотографию<input v-model="form.imageUrl" maxlength="2048" /></label>
        <MediaPicker :source="form.imageUrl" :alt="form.name" @select="form.imageUrl = $event.url" />
        <button v-if="form.imageUrl" type="button" @click="form.imageUrl = ''">Убрать фотографию из профиля</button>
        <label>Стаж<input v-model="form.experience" maxlength="100" /></label>
        <label>О специалисте<textarea v-model="form.description" maxlength="10000" rows="4" /></label>
        <div><p>Биография</p><RichTextEditor v-model="form.biographyHtml" placeholder="Добавьте биографию специалиста" /></div>
        <label>Образование<textarea v-model="form.education" maxlength="30000" rows="4" /></label>
        <label>Периодическая аккредитация<textarea v-model="form.accreditation" maxlength="30000" rows="4" /></label>
        <label>Квалификационная категория<textarea v-model="form.qualification" maxlength="30000" rows="4" /></label>

      </fieldset>
    </form>
    <button v-if="pending" type="button" :disabled="busy" @click="run(pending.endpoint.endsWith('/delete/') ? 'delete' : pending.endpoint.endsWith('/unpublish/') ? 'unpublish' : pending.endpoint.endsWith('/publish/') ? 'publish' : 'save')">Повторить запрос</button>
    <template v-if="profile">
      <p>Публикация обновит полный профиль, общий список и все связанные карточки. Состав и порядок сотрудников в услугах и подразделениях меняются при отдельной публикации этих материалов. Дополнительные блоки страницы сохраняются.</p>



      <a v-if="profile.publication.is_active" :href="profile.publication.path" target="_blank" rel="noopener">Открыть на сайте</a>
      <button v-if="profile.publication.is_active" type="button" :disabled="hasUnsaved" @click="run('unpublish')">Снять с сайта</button>
      <button type="button" :disabled="hasUnsaved" @click="run('delete')">Удалить сотрудника</button>
    </template>
    <button v-if="pageId && !profile" type="button" :disabled="busy || Boolean(pending)" @click="close">К списку сотрудников</button>
  </section>
</template>

<style scoped>
.employee-profile-form{margin:20px 0;max-width:680px}
fieldset,label{display:grid;gap:6px}fieldset{gap:12px;border:0;padding:0}
.unit-option{display:flex;align-items:center;margin:6px 0}
.unit-option input{width:auto}
input,textarea,button{padding:9px 12px;border:1px solid var(--editor-border,#dbe0e8);border-radius:6px;background:white;color:inherit;font:inherit}
button,a{margin:8px 12px 0 0}fieldset button{justify-self:start}
button:disabled{opacity:.55}
</style>
