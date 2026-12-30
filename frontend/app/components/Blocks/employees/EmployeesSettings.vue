<script setup>
import { createUuid } from '../../../shared/cryptoCompat.js'
import { computed, inject } from 'vue'
import EmployeePreviewPicker from './EmployeePreviewPicker.vue'
import LinkPicker from '../../ui/LinkPicker.vue'
import { employeeUrl } from '../../../shared/blocks/employees.js'
import CollectionEditor from '../../builder/settings/CollectionEditor.vue'
import EmployeeDirectoryPicker from '../../cms/directories/employees/EmployeeDirectoryPicker.vue'
import { useSettingsCollection } from '../../../composables/useSettingsCollection.js'
import { apiRequest } from '../../../api/index.js'
const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
const settings = computed(() => props.settings)
function updateSetting(key, value) { emit('update-setting', key, value) }
const previewEmployeeId = inject('previewEmployeeId', null)
const defaultEmployeeItems = []

const employeeItems = computed(() => {
  return Array.isArray(settings.value.items)
    ? settings.value.items
    : defaultEmployeeItems
})

function createEmployeeId() { return createUuid() }

const employees = useSettingsCollection(
  () => employeeItems.value,
  items => updateSetting('items', items),
  () => ({
    id: createEmployeeId(),
    name: 'Новый сотрудник',
    position: '', department: '', experience: '', description: '', imageUrl: '', linkUrl: '',
  }),
)
const updateEmployeeItem = employees.update
const linked = item => /^profile-[1-9][0-9]{0,9}$/.test(item.id || '')
const manualCount = computed(() => employeeItems.value.filter(item => !linked(item)).length)
const linkError = ref('')
async function detach(index, item) {
  linkError.value = ''
  try {
    const data = await apiRequest('/public/employees/resolve/?ids=' + item.id.slice(8))
    const current = data.items[0]
    if (!current) throw new Error('Профиль снят с сайта. Удалите карточку или выберите другого сотрудника.')
    updateSetting('items', employeeItems.value.map((row, i) => i === index ? { ...current, id: createEmployeeId() } : row))
  } catch (error) { linkError.value = error.message }
}
function connect(index, employee) {
  updateSetting('items', employeeItems.value.map((row, i) => i === index ? employee : row))
}
</script>

<template>
<div class="employee-settings">
  <details v-if="settings.title === 'Руководитель' && employeeItems.length === 1">
    <summary>Сменить руководителя · {{ employeeItems[0].name }}</summary>
    <p>Проверьте описание после замены. Сохранение изменит только черновик страницы.</p>
    <EmployeeDirectoryPicker :items="employeeItems" @select="employee => connect(0, employee)" />
  </details>
<p class="settings-description">В предпросмотре редактора видны черновики сотрудников. На сайте отображаются опубликованные профили. Ручные карточки сохраняют собственный текст. Состав и порядок подборки меняются после публикации этой страницы.</p>
<details v-if="employeeItems.length && settings.displayMode !== 'directory' && settings.displayMode !== 'selected'" class="employee-review">
  <summary>Проверить подборку сотрудников · {{ manualCount }} ручных из {{ employeeItems.length }}</summary>
  <ol><li v-for="(item, index) in employeeItems" :key="item.id">
    <strong>{{ item.name || 'Без имени' }}</strong> · {{ linked(item) ? 'Связан с общим профилем' : 'Ручная карточка' }}<span v-if="item.position"> · {{ item.position }}</span>
    <EmployeeDirectoryPicker v-if="!linked(item)" :items="employeeItems" :initial-query="item.name || ''" @select="employee => connect(index, employee)" />
  </li></ol>
  <p>Привязка каждой карточки подтверждается отдельно. Состав и порядок сохраняются в черновике страницы.</p>
</details>
<label>Содержимое блока
  <select :value="settings.displayMode || 'cards'" @change="updateSetting('displayMode', $event.target.value)">
    <option value="cards">Подборка сотрудников</option>
    <option value="directory">Все опубликованные сотрудники с поиском</option>
    <option value="selected">Общая страница выбранного сотрудника</option>
    <option v-if="settings.displayMode === 'profile'" value="profile">Полный профиль сотрудника</option>
  </select>
</label>
<p v-if="linkError" role="alert">{{ linkError }}</p>
        <EmployeePreviewPicker v-if="settings.displayMode === 'selected' && previewEmployeeId !== null" />
        <template v-if="settings.displayMode !== 'selected'">
        <label for="employees-title">Заголовок раздела</label>
        <input
          id="employees-title"
          :value="settings.title ?? ''"
          type="text"
          placeholder="Наши специалисты"
          @input="updateSetting('title', $event.target.value)"
        />

        <label for="employees-description">Описание раздела</label>
        <textarea
          id="employees-description"
          :value="settings.description ?? ''"
          rows="3"
          placeholder="Информация о врачах и специалистах"
          @input="updateSetting('description', $event.target.value)"
        />

        </template>
        <p v-if="settings.displayMode === 'profile'">Полные сведения, биографию и источник изменяйте через «Сотрудники» → «Редактировать профиль». Этот блок использует ту же общую запись.</p>
        <template v-if="settings.displayMode !== 'directory' && settings.displayMode !== 'profile' && settings.displayMode !== 'selected'">
        <EmployeeDirectoryPicker :items="employeeItems"
          @select="employee => updateSetting('items', [...employeeItems, employee])" />
        <CollectionEditor title="Карточки сотрудников" :items="employeeItems"
          :item-title="(item, index) => 'Сотрудник ' + (index + 1) + ' · ' + (item.name || 'Без названия')"
          add-label="Добавить сотрудника" remove-label="Удалить сотрудника"
          @add="employees.add" @move="employees.move" @remove="employees.remove">
          <template #default="{ item, index }">
            <template v-if="linked(item)">
              <p>{{ item.name }} — связан с общим профилем. Сведения изменяются в разделе «Сотрудники» и обновляются после публикации профиля.</p>
              <button type="button" @click="detach(index, item)">Сделать независимую ручную копию</button>
            </template>
            <template v-else>
            <p>Для связи с общим профилем откройте «Проверить подборку сотрудников» выше и выберите эту карточку.</p>
            <label :for="`employee-name-${index}`">ФИО</label>
            <input
              :id="`employee-name-${index}`"
              :value="item.name ?? ''"
              type="text"
              placeholder="Иванов Иван Иванович"
              @input="updateEmployeeItem(index, 'name', $event.target.value)"
            />

            <label :for="`employee-position-${index}`">Должность</label>
            <input
              :id="`employee-position-${index}`"
              :value="item.position ?? ''"
              type="text"
              placeholder="Врач-кардиолог"
              @input="updateEmployeeItem(index, 'position', $event.target.value)"
            />

            <label :for="`employee-department-${index}`">Отделение</label>
            <input
              :id="`employee-department-${index}`"
              :value="item.department ?? ''"
              type="text"
              placeholder="Кардиологическое отделение"
              @input="updateEmployeeItem(index, 'department', $event.target.value)"
            />

            <label :for="`employee-experience-${index}`">Стаж работы</label>
            <input
              :id="`employee-experience-${index}`"
              :value="item.experience ?? ''"
              type="text"
              placeholder="15 лет"
              @input="updateEmployeeItem(index, 'experience', $event.target.value)"
            />

            <label :for="`employee-phone-${index}`">Телефон</label>
            <input :id="`employee-phone-${index}`" type="tel" :value="item.phone ?? ''" placeholder="+7 (4162) …" @input="updateEmployeeItem(index, 'phone', $event.target.value)" />
            <label :for="`employee-phone-label-${index}`">Назначение телефона</label>
            <input :id="`employee-phone-label-${index}`" :value="item.phoneLabel ?? ''" placeholder="Например, приёмная" @input="updateEmployeeItem(index, 'phoneLabel', $event.target.value)" />
            <label :for="`employee-description-${index}`">Описание</label>
            <textarea
              :id="`employee-description-${index}`"
              :value="item.description ?? ''"
              rows="3"
              placeholder="Информация о специалисте"
              @input="updateEmployeeItem(index, 'description', $event.target.value)"
            />

            <label :for="`employee-image-${index}`">URL фотографии</label>
            <input
              :id="`employee-image-${index}`"
              :value="item.imageUrl ?? ''"
              type="url"
              placeholder="https://example.com/doctor.jpg"
              @input="updateEmployeeItem(index, 'imageUrl', $event.target.value)"
            />

            <img
              v-if="employeeUrl(item.imageUrl)"
              class="employee-editor-image"
              :src="employeeUrl(item.imageUrl)"
              :alt="item.name || 'Предварительный просмотр фотографии'"
            />

            <LinkPicker label="Страница специалиста (можно добавить позже)" :model-value="item.linkUrl ?? ''" @update:model-value="updateEmployeeItem(index,'linkUrl',$event)" />
            </template>
          </template>
        </CollectionEditor>
        </template>
      </div>
</template>

<style scoped>
.employee-settings { display: flex; flex-direction: column; gap: 12px; }
.employee-settings label { color: var(--aokb-ink); font-size: 13px; font-weight: 600; }
.employee-settings input, .employee-settings textarea { box-sizing: border-box; width: 100%; min-width: 0; padding: 10px; border: 1px solid var(--aokb-control-border); border-radius: 6px; color: var(--aokb-ink); background: #fff; font: inherit; }
.employee-settings textarea { resize: vertical; }
.employee-review { min-width:0;padding:12px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-md); }
.employee-review summary { cursor:pointer;font-weight:600; }
.employee-review ol { display:grid;gap:8px;max-height:40dvh;overflow:auto;margin:12px 0;padding-left:28px; }
.employee-review li { padding:8px;border-bottom:1px solid var(--editor-border);overflow-wrap:anywhere; }
.employee-review :deep(details) { margin-top:8px; }
.employee-review :deep(input) { box-sizing:border-box;max-width:100%; }
.employee-editor-image {
  display: block;
  width: 100%;
  max-height: 180px;
  object-fit: cover;
  object-position: center top;
  border-radius: 6px;
}

</style>
