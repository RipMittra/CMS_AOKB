<script setup>
import { ref } from 'vue'
import MediaPicker from '../../../builder/settings/MediaPicker.vue'
const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting', 'replace-settings'])
function updateSetting(key, value) { emit('update-setting', key, value) }
const mediaPicker = ref(null)
const captionInput = ref(null)
function focusField(field) {
  if (field === 'caption') captionInput.value?.focus()
  else mediaPicker.value?.openLibrary()
}
defineExpose({ focusField })
function choose(asset) {
  emit('replace-settings', { ...props.settings, src:asset.url, mediaId:asset.id, alt:asset.alt, caption:asset.caption })
}
</script>

<template>
  <div class="editor-fields">
        <MediaPicker ref="mediaPicker" :source="settings.src" :alt="settings.alt" :caption="settings.caption" @select="choose" />
        <label for="image-src">URL изображения</label>
        <input
          id="image-src"
          :value="settings.src ?? ''"
          type="url"
          placeholder="https://example.com/image.jpg"
          @input="emit('replace-settings', { ...settings, src:$event.target.value, mediaId:null })"
        />

        <label for="image-alt">Альтернативный текст</label>
        <input
          id="image-alt"
          :value="settings.alt ?? ''"
          type="text"
          placeholder="Опишите изображение"
          @input="updateSetting('alt', $event.target.value)"
        />

        <label for="image-caption">Подпись</label>
        <textarea
          id="image-caption"
          ref="captionInput"
          :value="settings.caption ?? ''"
          rows="3"
          placeholder="Подпись под изображением"
          @input="updateSetting('caption', $event.target.value)"
        ></textarea>
        <label>Ширина изображения
          <select :value="settings.displayWidth ?? 'auto'" @change="updateSetting('displayWidth', $event.target.value)">
            <option value="auto">По размеру изображения</option>
            <option value="half">Половина ширины блока</option>
            <option value="full">Вся ширина блока</option>
          </select>
        </label>


        <label><input type="checkbox" :checked="settings.openOriginal === true" style="width:auto" @change="updateSetting('openOriginal', $event.target.checked)" /> Увеличивать изображение поверх страницы</label>
        <div v-if="settings.src" class="image-preview">
          <span>Предварительный просмотр</span>
          <img
            :src="settings.src"
            :alt="settings.alt || 'Предварительный просмотр'"
          />
        </div>
  </div>
</template>

<style scoped>
label { color: var(--aokb-ink); font-size: 13px; font-weight: 600; }
input, textarea, select { box-sizing: border-box; width: 100%; min-width: 0; padding: 10px; border: 1px solid var(--aokb-control-border); border-radius: 6px; color: var(--aokb-ink); background: #fff; font: inherit; }
textarea { resize: vertical; }
.editor-fields { display: flex; flex-direction: column; gap: 10px; }
 .image-preview { display: flex; flex-direction: column; gap: 8px; margin-top: 4px; color: var(--aokb-muted); font-size: 12px; }
.image-preview img { display: block; max-width: 100%; max-height: 220px; object-fit: contain; border-radius: 6px; }
</style>
