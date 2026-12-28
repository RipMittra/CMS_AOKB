<script setup>
import { computed, ref, nextTick, inject } from 'vue'
import './settingsDesignSystem.css'
import { isNavigationCatalogType } from '../../../shared/blocks/navigationCatalog.js'
import { getBlockEditor } from './blockEditors.js'
import GalleryUpload from './GalleryUpload.vue'

const catalogEditor = inject('catalogEditor',null)

const props = defineProps({
  block: {
    type: Object,
    default: null,
  },
  documentBlocks: {
    type: Array,
    default: () => [],
  },
})

const emit = defineEmits(['update-block'])

const settings = computed(() => props.block?.settings ?? {})
const contentPanel = ref(null)
const customPanel = ref(null)
const registeredEditor = computed(() => getBlockEditor(props.block?.type))
const panelComponent = computed(() => registeredEditor.value?.component ?? null)
const panelProps = computed(() => ({
  ...(registeredEditor.value?.settingsProp === false ? {} : { settings: settings.value }),
  ...registeredEditor.value?.getProps?.({ documentBlocks: props.documentBlocks, block: props.block }),
}))
async function openContent(action) {
  await nextTick()
  if (action && customPanel.value?.focusField) customPanel.value.focusField(action)
  else contentPanel.value?.focus()
}
defineExpose({ openContent })

function replaceSettings(nextSettings) {
  if (!props.block) return
  emit('update-block', { ...props.block, settings: nextSettings })
}

function updateSetting(key, value, group) {
  if (!props.block) return

  emit('update-block', {
    ...props.block,
    settings: {
      ...props.block.settings,
      [key]: value,
    },
  }, group)
}

</script>

<template>
  <section class="settings">
    <p v-if="!block" class="empty">
      Выберите блок в рабочей области, чтобы изменить его настройки.
    </p>

    <template v-else>
      <div class="settings-heading">
      <h2>{{ block.settings?.title || block.name }}</h2>
      <p class="settings-description">Оформление задано единым стилем сайта. Здесь редактируется содержимое.</p>
      </div>
      <button v-if="catalogEditor?.context.value.catalog && !isNavigationCatalogType(block.type)" type="button" class="editor-button editor-button--compact" @click="catalogEditor.open((catalogEditor.context.value.detail || catalogEditor.context.value.entry).id)">Вернуться к описанию</button>
      <div id="aokb-panel-content" ref="contentPanel" class="settings-tab-panel" role="region" aria-label="Содержимое блока" tabindex="0">

    <GalleryUpload v-if="block.type === 'cardGroup' && block.id === 'about-video-cards'"
      :block="block" @change="emit('update-block', $event)" />
    <component v-if="panelComponent" :key="registeredEditor.instanceKey ?? block.id" :is="panelComponent" ref="customPanel"
        v-bind="panelProps"
      @update-setting="updateSetting" @replace-settings="replaceSettings"
    />
      <template v-else>
        <label for="block-title">Заголовок</label>
        <input
          id="block-title"
          :value="settings.title ?? ''"
          type="text"
          placeholder="Введите заголовок"
          @input="updateSetting('title', $event.target.value)"
        />

        <label for="block-description">Описание</label>
        <textarea
          id="block-description"
          :value="settings.description ?? ''"
          rows="5"
          placeholder="Введите описание блока"
          @input="updateSetting('description', $event.target.value)"
        ></textarea>
      </template>
      </div>

      <details :key="block.id" class="block-diagnostics">
        <summary>Сведения о блоке</summary>
        <dl>
          <dt>Тип</dt><dd>{{ block.type }}</dd>
          <dt>ID</dt><dd>{{ block.id }}</dd>
        </dl>
      </details>
    </template>
  </section>
</template>

<style scoped>
.block-diagnostics {
  color: var(--editor-ink-soft);
  font-size: 12px;
}

.block-diagnostics summary {
  cursor: pointer;
}

.block-diagnostics dl {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 4px 8px;
}

.block-diagnostics dd {
  margin: 0;
  overflow-wrap: anywhere;
  user-select: text;
}

.settings {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
  overflow: visible;
  padding-bottom: 12px;
  box-sizing: border-box;
}

.settings-heading {
  position: sticky;
  top: 0;
  z-index: 8;
  display: grid;
  gap: var(--editor-space-2);
  padding: var(--editor-space-1) 0 var(--editor-space-2);
  background: var(--editor-surface);
}

.settings-heading h2 {
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 15px;
}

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

.empty,
.hint {
  margin: 0;
  color: #64788a;
  font-size: 12px;
  line-height: 1.6;
}

.settings-description {
  color: #64788a;
  font-size: 12px;
  line-height: 1.5;
}

.settings-tabs {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(0, 1fr);
  gap: var(--editor-space-1);
  padding: var(--editor-space-1);
  border-radius: var(--editor-radius-md);
  background: var(--editor-canvas);
}

.settings-tabs button {
  min-height: var(--editor-control-height);
  border: 1px solid transparent;
  border-radius: var(--editor-radius-sm);
  color: var(--editor-ink-soft);
  font-size: var(--editor-control-font);
  font-weight: 600;
  cursor: pointer;
}

.settings-tabs button:hover {
  color: var(--editor-ink);
}

.settings-tabs button.active {
  background: var(--editor-surface);
  color: var(--editor-ink);
  border-color: var(--editor-border);
  border-bottom-color: var(--editor-selected-border);
}

.settings-tab-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

.settings-tab-panel input[readonly] {
  background: #f3f4f6;
  color: #52616e;
}

</style>
