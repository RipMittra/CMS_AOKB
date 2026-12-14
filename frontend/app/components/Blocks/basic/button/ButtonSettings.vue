<script setup>
import LinkPicker from '../../../ui/LinkPicker.vue'
import SettingsField from '../../../ui/SettingsField.vue'
const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting', 'replace-settings'])
function suggestContactLabel(contact) {
  if (props.settings.text?.trim()) return
  emit('replace-settings', { ...props.settings, url: contact.url, text: contact.label })
}
</script>

<template>
  <SettingsField label="Текст кнопки" for="block-setting-text">
    <input id="block-setting-text" type="text" :value="settings.text ?? ''"
      placeholder="Подробнее" @input="emit('update-setting', 'text', $event.target.value)" />
  </SettingsField>
  <LinkPicker label="Ссылка" :model-value="settings.url ?? ''"
    @update:model-value="emit('update-setting', 'url', $event)" @select-contact="suggestContactLabel" />
</template>

<style scoped>
input {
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
</style>
