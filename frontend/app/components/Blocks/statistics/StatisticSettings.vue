<script setup>
import CollectionItemActions from '../../builder/settings/CollectionItemActions.vue'
import { useSettingsCollection } from '../../../composables/useSettingsCollection.js'
const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting', 'replace-settings'])
const stats = useSettingsCollection(
  () => props.settings.items ?? [],
  items => emit('update-setting', 'items', items),
  () => ({
    id: `stat-${Date.now()}`,
    label: 'Новый показатель',
    value: 0,
    icon: 'patients',
    suffix: '',
  }),
)

function updateStat(index, key, value) {
  stats.update(index, key, key === 'value' ? Math.max(0, Number(value) || 0) : value)
}

</script>
<template>
  <h3>Статистика достижений</h3>
  <p class="settings-description">
    Настройте числовые показатели, подписи и иконки.
  </p>

  <div
    v-for="(item, index) in settings.items ?? []"
    :key="item.id"
    class="stat-editor"
  >
    <div class="stat-editor-heading">
      <strong>Показатель {{ index + 1 }}</strong>

      <CollectionItemActions :index="index" :count="settings.items.length"
        @move="stats.move(index, $event)" @remove="stats.remove(index)" />
    </div>

    <label>
      Подпись
      <input
        :value="item.label"
        type="text"
        placeholder="Например, Пациенты"
        @input="updateStat(index, 'label', $event.target.value)"
      />
    </label>

    <label>
      Количество
      <input
        :value="item.value"
        type="number"
        min="0"
        step="1"
        @input="updateStat(index, 'value', $event.target.value)"
      />
    </label>

    <label>
      Иконка
      <select
        :value="item.icon"
        @change="updateStat(index, 'icon', $event.target.value)"
      >
        <option value="patients">Пациенты</option>
        <option value="operations">Операции</option>
        <option value="employees">Сотрудники</option>
        <option value="beds">Койки</option>
      </select>
    </label>

    <label>
      Символ после числа
      <input
        :value="item.suffix ?? ''"
        type="text"
        placeholder="Например, +"
        @input="updateStat(index, 'suffix', $event.target.value)"
      />
    </label>
  </div>

  <button type="button" class="add-button" @click="stats.add()">
    + Добавить показатель
  </button>
</template>
<style scoped>

label {
  color: #344b5f;
  font-size: 13px;
  font-weight: 600;
}

input,
textarea,
select {
  box-sizing: border-box;
  width: 100%;
  min-width: 0;
  padding: 10px;
  border: 1px solid #ccd9e2;
  border-radius: 6px;
  color: #233447;
  background: #fff;
  font: inherit;
}

textarea {
  resize: vertical;
}

.settings-description {
  color: #64788a;
  font-size: 12px;
  line-height: 1.5;
}
/* UI 2.0.1: statistic editor headings */

.stat-editor {
  min-width: 0;
  box-sizing: border-box;
}

.stat-editor-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  min-width: 0;
  margin-bottom: 10px;
}

.stat-editor-heading strong {
  flex: 1 1 130px;
  min-width: 0;
  overflow-wrap: anywhere;
}

.stat-editor-heading .remove-button {
  flex: 0 0 auto;
  position: static;
  margin: 0;
}
</style>
