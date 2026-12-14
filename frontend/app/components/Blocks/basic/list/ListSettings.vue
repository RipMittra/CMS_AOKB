<script setup>
const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
function updateSetting(key, value) { emit('update-setting', key, value) }
function updateListItem(index, value) { const items = [...(props.settings.items ?? [])]; items[index] = value; updateSetting('items', items) }
function addListItem() { updateSetting('items', [...(props.settings.items ?? []), 'Новый пункт']) }
function removeListItem(index) { const items = [...(props.settings.items ?? [])]; items.splice(index, 1); updateSetting('items', items) }
</script>

<template>
  <div class="editor-fields">
        <label for="list-title">Заголовок списка</label>
        <input
          id="list-title"
          :value="settings.title ?? ''"
          type="text"
          placeholder="Введите заголовок"
          @input="updateSetting('title', $event.target.value)"
        />

        <label for="list-type">Тип списка</label>
        <select
          id="list-type"
          :value="settings.listType ?? 'bullet'"
          @change="updateSetting('listType', $event.target.value)"
        >
          <option value="bullet">Маркированный</option>
          <option value="number">Нумерованный</option>
        </select>

        <label>Пункты списка</label>
        <label><input type="checkbox" :checked="settings.searchable === true" @change="updateSetting('searchable', $event.target.checked)" /> Показывать поиск по списку</label>

        <div
          v-for="(item, index) in settings.items ?? []"
          :key="index"
          class="list-item-editor"
        >
          <input
            :aria-label="`Пункт списка ${index + 1}`"
            :value="item"
            type="text"
            :placeholder="`Пункт ${index + 1}`"
            @input="updateListItem(index, $event.target.value)"
          />

          <button
            type="button"
            class="remove-item"
            :aria-label="`Удалить пункт ${index + 1}`"
            @click="removeListItem(index)"
          >
            ×
          </button>
        </div>

        <button type="button" class="add-item" @click="addListItem">
          + Добавить пункт
        </button>
  </div>
</template>

<style scoped>
label { color: var(--aokb-ink); font-size: 13px; font-weight: 600; }
input, textarea, select { box-sizing: border-box; width: 100%; min-width: 0; padding: 10px; border: 1px solid var(--aokb-control-border); border-radius: 6px; color: var(--aokb-ink); background: #fff; font: inherit; }
input[type="checkbox"] {width:auto}
textarea { resize: vertical; }
.editor-fields { display: flex; flex-direction: column; gap: 10px; }
 .list-item-editor { display: flex; align-items: center; gap: 6px; }
.remove-item { flex-shrink: 0; width: 36px; height: 36px; border: 1px solid var(--aokb-danger-line); border-radius: 6px; background: #fff; color: var(--aokb-danger); font-size: 20px; cursor: pointer; }
.add-item { padding: 10px; border: 1px dashed var(--aokb-accent); border-radius: 6px; background: var(--aokb-accent-soft); color: var(--aokb-ink); font-weight: 600; cursor: pointer; }
</style>
