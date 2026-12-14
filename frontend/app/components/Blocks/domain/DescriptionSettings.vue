<script setup>
import RichTextEditor from '../../ui/RichTextEditor.vue'
import { resolveRichText } from '~/utils/sanitize'
defineProps({ settings: { type: Object, required: true }, blockId: String })
const emit = defineEmits(['update-setting', 'replace-settings'])
</script>
<template>
        <label for="block-title">Заголовок</label>
        <input
          id="block-title"
          :value="settings.title ?? ''"
          type="text"
          placeholder="Введите заголовок"
          @input="emit('update-setting', 'title', $event.target.value)"
        />

        <div id="formatted-block-description">Описание</div>
        <RichTextEditor
          :key="blockId" aria-labelledby="formatted-block-description" min-height="7rem"
          :model-value="settings.descriptionHtml ?? resolveRichText(undefined, settings.description)"
          @edit="(value, group) => emit('update-setting', 'descriptionHtml', value, group)"
        />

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

</style>
