<script setup>
import { computed } from 'vue'
import LinkPicker from '../../ui/LinkPicker.vue'
import { employeeUrl } from '../../../shared/blocks/employees.js'
import CollectionEditor from '../../builder/settings/CollectionEditor.vue'
import EmployeeDirectoryPicker from '../../cms/directories/employees/EmployeeDirectoryPicker.vue'
import { useSettingsCollection } from '../../../composables/useSettingsCollection.js'
const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
const settings = computed(() => props.settings)
function updateSetting(key, value) { emit('update-setting', key, value) }
const defaultEmployeeItems = []

const employeeItems = computed(() => {
  return Array.isArray(settings.value.items)
    ? settings.value.items
    : defaultEmployeeItems
})

function createEmployeeId() {
  return typeof crypto !== 'undefined' &&
    typeof crypto.randomUUID === 'function'
    ? crypto.randomUUID()
    : `employee-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`
}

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
</script>

<template>
<div class="employee-settings">
<p class="settings-description">Карточки можно заполнить без страницы специалиста. Ссылку на профиль добавьте позже; до этого «Подробнее» не отображается.</p>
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

        <EmployeeDirectoryPicker :items="employeeItems"
          @select="employee => updateSetting('items', [...employeeItems, employee])" />
        <CollectionEditor title="Карточки сотрудников" :items="employeeItems"
          :item-title="(item, index) => 'Сотрудник ' + (index + 1) + ' · ' + (item.name || 'Без названия')"
          add-label="Добавить сотрудника" remove-label="Удалить сотрудника"
          @add="employees.add" @move="employees.move" @remove="employees.remove">
          <template #default="{ item, index }">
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
        </CollectionEditor>
      </div>
</template>

<style scoped>
.employee-settings { display: flex; flex-direction: column; gap: 12px; }
.employee-settings label { color: var(--aokb-ink); font-size: 13px; font-weight: 600; }
.employee-settings input, .employee-settings textarea { box-sizing: border-box; width: 100%; min-width: 0; padding: 10px; border: 1px solid var(--aokb-control-border); border-radius: 6px; color: var(--aokb-ink); background: #fff; font: inherit; }
.employee-settings textarea { resize: vertical; }
.employee-editor-image {
  display: block;
  width: 100%;
  max-height: 180px;
  object-fit: cover;
  object-position: center top;
  border-radius: 6px;
}

</style>
