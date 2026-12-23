<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch, inject } from 'vue'
import BuilderTree from './BuilderTree.vue'
import BlockActions from '../BlockActions.vue'
import { getLayoutDefinition } from '../../../shared/blocks/layouts.js'
import { findBlock } from '../../../shared/blocks/tree.js'
import { catalogLabels } from '../../../shared/blocks/catalogEditor.js'
import { blockIcon } from '../../../shared/editorDesign.js'
import { EDITOR_TOOLTIPS } from '../../../shared/editorHints.js'
const props = defineProps({ block: { type: Object, required: true }, index: Number, siblings: Array, selectedId: [String, Number], depth: { type: Number, default: 0 }, disabled: Boolean, bulkMode: Boolean, bulkIds: Array, eligibleIds: Array })
const emit = defineEmits(['select','move','duplicate','visibility','lock','remove','bulk-toggle'])
function choose() { if (props.bulkMode) { if (props.eligibleIds?.includes(props.block.id)) emit('bulk-toggle', props.block.id) } else emit('select', props.block.id) }
const catalogEditor = inject('catalogEditor',null)
const typeLabel = computed(() => {
  const catalog = catalogEditor?.catalogFor(props.block.id)
  const labels = catalogLabels(catalog)
  return props.block.type === 'catalogEntry' ? labels.entry : props.block.type === 'catalogDetail' ? labels.detail : props.block.name || props.block.type
})
const collapsed = ref(false)
const row = ref(null)
const titleElement = ref(null)
const titleIsClipped = ref(false)
let titleResizeObserver
const children = computed(() => Array.isArray(props.block.children) ? props.block.children : [])
const summary = computed(() => props.block.settings?.title || props.block.settings?.text || props.block.settings?.caption || '')
const displayTitle = computed(() => summary.value || props.block.name || props.block.type)
function updateTitleClipping() {
  const element = titleElement.value
  titleIsClipped.value = Boolean(element && (
    element.scrollHeight > element.clientHeight + 1 || element.scrollWidth > element.clientWidth + 1
  ))
}
const containsSelection = computed(() => Boolean(props.selectedId && findBlock(children.value, props.selectedId)))
watch(containsSelection, contains => { if (contains) collapsed.value = false }, { immediate: true })
function revealSelection() {
  if (props.selectedId !== props.block.id) return
  nextTick(() => {
    const element = row.value
    const scrollContainer = element?.closest('.navigator-content')
    if (!scrollContainer || !element.getClientRects().length) return

    const rowBounds = element.getBoundingClientRect()
    const containerBounds = scrollContainer.getBoundingClientRect()
    if (rowBounds.top < containerBounds.top) scrollContainer.scrollTop += rowBounds.top - containerBounds.top
    else if (rowBounds.bottom > containerBounds.bottom) scrollContainer.scrollTop += rowBounds.bottom - containerBounds.bottom
  })
}
watch(() => props.selectedId, revealSelection)
onMounted(revealSelection)
onMounted(async () => {
  await nextTick()
  updateTitleClipping()
  if (titleElement.value && typeof ResizeObserver !== 'undefined') {
    titleResizeObserver = new ResizeObserver(updateTitleClipping)
    titleResizeObserver.observe(titleElement.value.parentElement ?? titleElement.value)
  }
})
watch(displayTitle, async () => { await nextTick(); updateTitleClipping() })
onUnmounted(() => titleResizeObserver?.disconnect())
</script>
<template>
  <article ref="row" class="builder-block" :class="{ selected: bulkMode ? bulkIds?.includes(block.id) : selectedId === block.id, 'block-hidden': block.hidden, 'block-locked': block.locked }" @click="choose()">
    <button v-if="getLayoutDefinition(block.type)" type="button" class="editor-button editor-button--compact editor-button--quiet editor-button--icon compact-tree-control collapse-toggle" :aria-expanded="!collapsed" :aria-label="collapsed ? 'Раскрыть контейнер' : 'Свернуть контейнер'" @click.stop="collapsed = !collapsed"><UIcon :name="collapsed ? 'i-tabler-chevron-right' : 'i-tabler-chevron-down'" :size="14" mode="svg" aria-hidden="true" /></button>
    <span
      v-else
      class="tree-toggle-placeholder"
      aria-hidden="true"
    ></span>

    <input v-if="bulkMode" type="checkbox" :checked="bulkIds?.includes(block.id)" :disabled="!eligibleIds?.includes(block.id)" :aria-label="`Выбрать блок: ${displayTitle}`" @click.stop @change="choose()" />
    <UTooltip v-else :text="EDITOR_TOOLTIPS.dragHandle">
      <button
        type="button"
        class="editor-button editor-button--compact
              editor-button--quiet editor-button--icon
              compact-tree-control drag-handle block-icon"
        :class="{ 'is-container': !!getLayoutDefinition(block.type) }"
        :disabled="block.locked || disabled"
        :draggable="!block.locked && !disabled"
        :aria-label="`Перетащить блок: ${displayTitle}`"
        @dragstart.stop="
          $event.dataTransfer.setData(
            'application/x-aokb-id',
            block.id
          )
        "
        @click.stop="choose()"
      >
        <UIcon
          :name="blockIcon(block.type)"
          :size="15"
          mode="svg"
          aria-hidden="true"
        />
      </button>
    </UTooltip>


    <UTooltip :text="displayTitle" :disabled="!titleIsClipped">
      <button type="button" lang="ru" class="block-info" :aria-pressed="selectedId === block.id" @click.stop="choose()">
        <strong ref="titleElement" class="block-type">{{ displayTitle }}</strong>
        <span v-if="summary" class="block-summary">{{ typeLabel }}</span>
      </button>
    </UTooltip>
    <span v-if="getLayoutDefinition(block.type) && children.length" class="state-indicator" :title="`Вложенных блоков: ${children.length}`" :aria-label="`Вложенных блоков: ${children.length}`">{{ children.length }}</span>
    <span v-if="block.hidden" class="state-indicator" title="Скрыт" role="img" aria-label="Скрыт"><UIcon name="i-tabler-eye-off" :size="14" mode="svg" aria-hidden="true" /></span>
    <span v-if="block.locked" class="state-indicator" title="Заблокирован" role="img" aria-label="Заблокирован"><UIcon name="i-tabler-lock" :size="14" mode="svg" aria-hidden="true" /></span>
    <BlockActions v-if="!bulkMode" compact :block="block" :disabled="disabled"
      :can-move-up="index > 0 && !siblings[index - 1]?.locked"
      :can-move-down="index < siblings.length - 1 && !siblings[index + 1]?.locked"
      @move="(id, direction) => emit('move', id, direction)" @duplicate="emit('duplicate', $event)"
      @visibility="emit('visibility', $event)" @lock="emit('lock', $event)" @remove="emit('remove', $event)" />
  </article>
  <div v-if="getLayoutDefinition(block.type)" v-show="!collapsed" class="nested-children">
    <BuilderTree :blocks="children" :parent-id="block.id" :disabled="disabled || block.locked" :selected-id="selectedId" :bulk-mode="bulkMode" :bulk-ids="bulkIds" :eligible-ids="eligibleIds" @bulk-toggle="emit('bulk-toggle',$event)" :depth="depth + 1" @select="emit('select', $event)" @move="(id, direction) => emit('move', id, direction)" @duplicate="emit('duplicate', $event)" @visibility="emit('visibility', $event)" @lock="emit('lock', $event)" @remove="emit('remove', $event)" />
  </div>
</template>

<style scoped>
/* Основная строка дерева */

.builder-block {
  display: flex;
  align-items: center;
  gap: 3px;
  min-height: 28px;
  min-width: 0;
  padding: 2px 4px;

  border: 1px solid transparent;
  border-radius: var(--editor-radius-sm);

  background: transparent;
  cursor: pointer;
}

.builder-block:hover {
  background: var(--editor-canvas);
}

.builder-block.selected {
  background: var(--editor-selected);
  border-color: transparent;

  box-shadow:
    inset 2px 0 var(--editor-selected-border);
}


/* Скрытые и заблокированные блоки */

.block-hidden .block-type,
.block-hidden .block-icon {
  opacity: 0.45;
}

.block-locked:not(.selected) {
  box-shadow: inset 2px 0 var(--editor-ink-soft);
}


/* Стрелки раскрытия и перетаскивание */

.builder-block .compact-tree-control {
  box-sizing: border-box;

  flex: 0 0 20px;
  width: 20px;
  min-width: 20px;
  min-height: 24px;

  padding: 0;
}

.tree-toggle-placeholder {
  flex: 0 0 20px;
  width: 20px;
}

.drag-handle {
  cursor: grab;
  touch-action: none;
}

.drag-handle:active {
  cursor: grabbing;
}

.drag-handle:disabled {
  cursor: not-allowed;
}


/* Иконки типов блоков */

.block-icon {
  display: grid;
  place-items: center;

  flex: 0 0 18px;
  width: 18px;
  height: 22px;

  color: var(--editor-ink-soft);
  background: transparent;
}

.block-icon.is-container {
  color: var(--brand-orange-dark, #a74400);
}


/* Название блока */

.block-info {
  display: flex;
  align-items: center;

  flex: 1;
  min-width: 0;
  min-height: 24px;

  padding: 0;

  text-align: left;
}

.block-type {
  display: block;

  width: 100%;
  min-width: 0;

  font-size: 12px;
  font-weight: 500;
  line-height: 1.4;

  color: var(--editor-ink);

  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.builder-block.selected .block-type {
  font-weight: 600;
}

/* Дополнительную строку с типом блока
   пока скрываем для компактности */

.block-summary {
  display: none;
}


/* Индикаторы состояния */

.state-indicator {
  display: inline-flex;
  align-items: center;

  flex-shrink: 0;

  color: var(--editor-ink-soft);
  font-size: 10px;
}


/* Вложенные блоки */

.nested-children {
  margin-left: 13px;
  padding-left: 4px;

  border-left: 1px solid var(--editor-border);
}


/* Контекстное меню */

.builder-block :deep(.block-actions--compact) {
  flex-shrink: 0;
}

.builder-block :deep(.block-actions--compact > .block-action-trigger) {
  width: 24px;
  min-width: 24px;
  min-height: 24px;

  padding: 2px;
}


@media (hover: hover) and (pointer: fine) {
  .builder-block :deep(
    .block-actions--compact > .block-action-trigger
  ) {
    opacity: 0;
    transition: opacity 0.12s ease;
  }

  .builder-block:hover :deep(
    .block-actions--compact > .block-action-trigger
  ),
  .builder-block:focus-within :deep(
    .block-actions--compact > .block-action-trigger
  ),
  .builder-block.selected :deep(
    .block-actions--compact > .block-action-trigger
  ),
  .builder-block :deep(
    .block-actions--compact.is-open > .block-action-trigger
  ) {
    opacity: 1;
  }
}


/* Устройства с сенсорным управлением */

@media (pointer: coarse) {
  .builder-block {
    min-height: 44px;
    gap: 4px;
  }

  .builder-block .compact-tree-control {
    flex-basis: 36px;
    width: 36px;
    min-width: 36px;
    min-height: 36px;
  }

  .tree-toggle-placeholder {
    flex-basis: 36px;
    width: 36px;
  }

  .builder-block :deep(.block-actions--compact > .block-action-trigger) {
    width: 36px;
    min-width: 36px;
    min-height: 36px;
  }
}


/* Отключение анимации при необходимости */

@media (prefers-reduced-motion: reduce) {
  .builder-block .drag-handle,
  .builder-block :deep(.block-actions--compact > .block-action-trigger) {
    transition: none;
  }
}

/* Компактное дерево для настольных устройств */

@media (hover: hover) and (pointer: fine) {
  .builder-block {
    gap: 2px;
    min-height: 24px;
    padding: 0 2px;
  }

  .builder-block .compact-tree-control {
    flex: 0 0 18px;
    width: 18px;
    min-width: 18px;
    height: 22px;
    min-height: 22px;
    padding: 0;
  }

  .tree-toggle-placeholder {
    flex: 0 0 18px;
    width: 18px;
  }

  .block-info {
    min-height: 22px;
  }

  .builder-block .block-icon {
    flex: 0 0 18px;
    width: 18px;
    min-width: 18px;
    height: 22px;
    min-height: 22px;
    padding: 0;
    background: transparent;
  }

  .builder-block .drag-handle {
    opacity: 1;
  }

  .builder-block .drag-handle:disabled {
    opacity: 0.6;
  }

  .nested-children {
    margin-left: 7px;
    padding-left: 3px;
  }

  .builder-block :deep(
    .block-actions--compact > .block-action-trigger
  ) {
    width: 20px;
    min-width: 20px;
    height: 22px;
    min-height: 22px;
    padding: 0;
  }

  .state-indicator {
    font-size: 10px;
  }
}
</style>