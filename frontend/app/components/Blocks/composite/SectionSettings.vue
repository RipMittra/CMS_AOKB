<script setup>
import SettingsField from '../../ui/SettingsField.vue'
defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting', 'replace-settings'])
</script>
<template>
  <SettingsField label="Название секции" for="block-setting-title">
    <input id="block-setting-title" type="text" :value="settings.title ?? ''" @input="emit('update-setting', 'title', $event.target.value)" />
  </SettingsField>
  <label class="section-option"><input type="checkbox" :checked="settings.collapsible === true" @change="emit('update-setting', 'collapsible', $event.target.checked)" /> Показывать содержимое по раскрытию</label>
  <p v-if="settings.collapsible">Посетитель увидит название секции и сможет раскрыть её. В редакторе содержимое открыто для редактирования.</p>
  <p>Добавляйте дочерние блоки через «+» в структуре. В секцию можно добавить вложенный блок «Вкладки».</p>
</template>
<style scoped>
input[type="text"] {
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
.section-option { display:flex; gap:8px; align-items:center; }
</style>
