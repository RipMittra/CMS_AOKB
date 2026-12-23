<script setup lang="ts">
import { computed } from 'vue'
import { resolveRichText } from '~/utils/sanitize'
import type { TextBlockSettings } from './Defaults'

import SettingsField from '~/components/ui/SettingsField.vue'
import RichTextEditor from '~/components/ui/RichTextEditor.vue'

const props = defineProps<{ settings: TextBlockSettings }>()
const emit = defineEmits<{ 'update-setting': [key: keyof TextBlockSettings, value: any, group?: symbol] }>()

const update = <K extends keyof TextBlockSettings>(key: K, value: TextBlockSettings[K]) =>
  emit('update-setting', key, value)

const title = computed({
  get: () => props.settings.title ?? '',
  set: v => update('title', v),
})

const accent = computed({
  get: () => props.settings.accent ?? (props.settings.presentation === 'lead'),
  set: v => update('accent', v),
})

const content = computed(() => props.settings.descriptionHtml ?? resolveRichText(undefined, props.settings.description))

</script>

<template>
  <div class="settings-root">
    <SettingsField label="Оформление">
      <label class="accent-toggle"><input v-model="accent" type="checkbox" /> Акцентное оформление</label>
    </SettingsField>
    <SettingsField label="Заголовок блока">
      <input v-model="title" type="text" placeholder="Введите заголовок" class="settings-input" />
    </SettingsField>

    <SettingsField
      label="Текст — визуальный редактор"
    >
      <RichTextEditor class="settings-text-editor" :model-value="content" @edit="(value, group) => emit('update-setting', 'descriptionHtml', value, group)" />
    </SettingsField>

  </div>
</template>

<style scoped>
.accent-toggle { display: flex; align-items: center; gap: 8px; }
.settings-root { min-width: 0; }
.settings-text-editor {
  min-width: 0;
  max-width: 100%;
  border: 1px solid var(--aokb-control-border, #dbe0e8);
  border-radius: var(--aokb-field-radius, 7px);
  background: #fff;
  color: var(--aokb-ink, #313b48);
}
.settings-text-editor:focus-within {
  border-color: var(--aokb-accent, #ff6f15);
  outline: 2px solid var(--aokb-accent, #ff6f15);
  outline-offset: 1px;
}
.settings-text-editor :deep([contenteditable="true"]) {
  box-sizing: border-box;
  padding: 12px;
  font-size: 14px;
  overflow-wrap: anywhere;
}
.settings-text-editor :deep([contenteditable="true"] p) { line-height: 1.6; }
.settings-text-editor :deep([contenteditable="true"] > *) { margin-block: 0 12px; }
.settings-text-editor :deep([contenteditable="true"] > :last-child) { margin-bottom: 0; }
.settings-input {
  box-sizing: border-box;
  width: 100%;
  min-width: 0;
  padding: 10px;
  border: 1px solid var(--aokb-control-border);
  border-radius: 6px;
  color: var(--aokb-ink);
  background: white;
  font: inherit;
}
</style>
