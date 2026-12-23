<script setup>
import { computed } from 'vue'
import SettingsField from '../../../ui/SettingsField.vue'
const props = defineProps({ settings: { type: Object, required: true }, documentBlocks: { type: Array, default: () => [] } })
const emit = defineEmits(['update-setting', 'replace-settings'])
const fields = [
    { key: 'text', label: 'Текст заголовка', placeholder: 'Введите заголовок', maxLength: 1000 },
    { key: 'level', label: 'Уровень заголовка', defaultValue: 'h2', hint: 'Используйте H1 для главного заголовка страницы, H2 — для раздела, H3 и ниже — для вложенных подразделов. Не выбирайте уровень только ради размера текста.', options: [
      ['h1', 'H1 — главный заголовок страницы'],
      ['h2', 'H2 — заголовок раздела'],
      ['h3', 'H3 — подраздел'],
      ['h4', 'H4 — вложенный подраздел'],
      ['h5', 'H5 — глубокий уровень'],
      ['h6', 'H6 — глубокий уровень'],
    ] },
    { key: 'align', label: 'Выравнивание текста', defaultValue: 'left', hint: 'Применяется только к этому заголовку.', options: [
      ['left', 'По левому краю'],
      ['center', 'По центру'],
      ['right', 'По правому краю'],
    ] },
  ]
function countEmbeddedH1(value) {
  if (Array.isArray(value)) return value.reduce((total, item) => total + countEmbeddedH1(item), 0)
  if (!value || typeof value !== 'object') return 0
  return Object.entries(value).reduce((total, [key, item]) => {
    if (/Html$/i.test(key) && typeof item === 'string') return total + (item.match(/<h1\b[^>]*>/gi)?.length ?? 0)
    if (item && typeof item === 'object') return total + countEmbeddedH1(item)
    return total
  }, 0)
}
const pageH1Count = computed(() => {
  let total = 0
  const visit = nodes => {
    for (const node of nodes ?? []) {
      if (node.hidden) continue
      if (node.type === 'heading' && (node.settings?.level ?? 'h2') === 'h1') total++
      total += countEmbeddedH1(node.settings)
      visit(node.children)
    }
  }
  visit(props.documentBlocks)
  return total
})
</script>

<template>
  <SettingsField v-for="field in fields" :key="field.key" :label="field.label" :hint="field.hint" :for="`block-setting-${field.key}`">
    <select v-if="field.options" :id="`block-setting-${field.key}`"
      :value="settings[field.key] ?? field.defaultValue" @change="emit('update-setting', field.key, $event.target.value)">
      <option v-for="[value, label] in field.options" :key="value" :value="value">{{ label }}</option>
    </select>
    <input v-else :id="`block-setting-${field.key}`" type="text" :value="settings[field.key] ?? ''"
      :placeholder="field.placeholder" :maxlength="field.maxLength" @input="emit('update-setting', field.key, $event.target.value)" />
  </SettingsField>
  <SettingsField label="Индивидуальное оформление">
    <label class="heading-toggle"><input type="checkbox" :checked="settings.customHeadingStyle === true" @change="emit('update-setting', 'customHeadingStyle', $event.target.checked)" /> Использовать индивидуальные размеры и отступы</label>
  </SettingsField>
  <p class="settings-description">Текст задаётся для этой страницы. По умолчанию размер и отступы определяются уровнем заголовка. Для собственных размеров включите индивидуальное оформление и задайте значения в настройках внешнего вида. Изменения появятся на сайте после публикации страницы.</p>
  <p v-if="!settings.text?.trim()" class="settings-description" role="status">Введите текст заголовка. Пустой заголовок не отображается на сайте.</p>
  <p v-if="pageH1Count === 0" class="settings-description" role="status">Среди блоков страницы не найден H1. Проверьте, есть ли главный заголовок в шаблоне страницы, прежде чем назначать его здесь.</p>
  <p v-if="pageH1Count > 1" class="settings-description" role="status">
    На странице найдено несколько H1. Оставьте этот уровень только у главного заголовка, а разделам назначьте H2 или ниже.
  </p>
</template>

<style scoped>
input:not([type="checkbox"]), select {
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
.heading-toggle { display: flex; align-items: center; gap: 8px; }
.settings-description {
  color: #64788a;
  font-size: 12px;
  line-height: 1.5;
}
</style>
