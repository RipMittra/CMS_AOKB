<script setup>
import LinkPicker from '../../../ui/LinkPicker.vue'
import SettingsField from '../../../ui/SettingsField.vue'
import { uploadVideo } from '../../../../api/media.js'
import { onBeforeUnmount, ref } from 'vue'
const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting', 'replace-settings'])
const uploading = ref(false)
const message = ref('')
let disposed = false
onBeforeUnmount(() => { disposed = true })
async function selectVideo(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file || uploading.value) return
  if (!/\.mp4$/i.test(file.name) || file.size > 512 * 1024 * 1024) {
    message.value = 'Выберите файл MP4 размером до 512 МБ.'
    return
  }
  const slot = props.settings.videoSlot
  const previous = props.settings.url
  uploading.value = true
  message.value = 'Загрузка видео…'
  try {
    const asset = await uploadVideo(file)
    if (disposed || props.settings.videoSlot !== slot || props.settings.url !== previous) {
      message.value = 'Выбран другой блок или изменена ссылка. Видео не привязано.'
      return
    }
    emit('update-setting', 'url', asset.url)
    message.value = 'Видео привязано к этой кнопке. Сохраните черновик. Посетители увидят изменение после публикации.'
  } catch {
    message.value = 'Не удалось загрузить MP4. Прежняя ссылка сохранена.'
  } finally { uploading.value = false }
}
function suggestContactLabel(contact) {
  if (props.settings.text?.trim()) return
  emit('replace-settings', { ...props.settings, url: contact.url, text: contact.label })
}
</script>

<template>
  <label v-if="settings.videoSlot">
    Заменить ссылку на видеофайл MP4 (до 512 МБ)
    <input type="file" accept="video/mp4,.mp4" :disabled="uploading" @change="selectVideo">
    <span role="status">{{ message }}</span>
  </label>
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
