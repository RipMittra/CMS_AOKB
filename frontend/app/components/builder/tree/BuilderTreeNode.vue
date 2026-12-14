<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch, inject } from 'vue'
import BuilderTree from './BuilderTree.vue'
import BlockActions from '../BlockActions.vue'
import { LAYOUTS } from '../../../shared/blocks/layouts.js'
import { findBlock } from '../../../shared/blocks/tree.js'
import { catalogLabels } from '../../../shared/blocks/catalogEditor.js'
import { blockIcon } from '../../../shared/editorDesign.js'
import { EDITOR_TOOLTIPS } from '../../../shared/editorHints.js'
const props = defineProps({ block: { type: Object, required: true }, index: Number, siblings: Array, selectedId: [String, Number], depth: { type: Number, default: 0 }, disabled: Boolean })
const emit = defineEmits(['select','move','duplicate','visibility','lock','remove'])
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
  <article ref="row" class="builder-block" :class="{ selected: selectedId === block.id, 'block-hidden': block.hidden, 'block-locked': block.locked }" @click="emit('select', block.id)">
    <button v-if="LAYOUTS[block.type]" type="button" class="editor-button editor-button--compact editor-button--quiet editor-button--icon compact-tree-control collapse-toggle" :aria-expanded="!collapsed" :aria-label="collapsed ? 'Раскрыть контейнер' : 'Свернуть контейнер'" @click.stop="collapsed = !collapsed"><UIcon :name="collapsed ? 'i-tabler-chevron-right' : 'i-tabler-chevron-down'" :size="14" mode="svg" aria-hidden="true" /></button>
    <UTooltip :text="EDITOR_TOOLTIPS.dragHandle">
      <button type="button" class="editor-button editor-button--compact editor-button--quiet editor-button--icon compact-tree-control drag-handle" :disabled="block.locked || disabled" :draggable="!block.locked && !disabled" @dragstart.stop="$event.dataTransfer.setData('application/x-aokb-id', block.id)" aria-label="Перетащить, чтобы изменить порядок блока" @click.stop><UIcon name="i-tabler-grip-vertical" :size="15" mode="svg" aria-hidden="true" /></button>
    </UTooltip>
    <span class="block-icon"><UIcon :name="blockIcon(block.type)" :size="15" mode="svg" aria-hidden="true" /></span>
    <UTooltip :text="displayTitle" :disabled="!titleIsClipped">
      <button type="button" lang="ru" class="block-info" :aria-pressed="selectedId === block.id" @click.stop="emit('select', block.id)">
        <strong ref="titleElement" class="block-type">{{ displayTitle }}</strong>
        <span v-if="summary" class="block-summary">{{ typeLabel }}</span>
      </button>
    </UTooltip>
    <span v-if="LAYOUTS[block.type] && children.length" class="state-indicator" :title="`Вложенных блоков: ${children.length}`" :aria-label="`Вложенных блоков: ${children.length}`">{{ children.length }}</span>
    <span v-if="block.hidden" class="state-indicator" title="Скрыт" role="img" aria-label="Скрыт"><UIcon name="i-tabler-eye-off" :size="14" mode="svg" aria-hidden="true" /></span>
    <span v-if="block.locked" class="state-indicator" title="Заблокирован" role="img" aria-label="Заблокирован"><UIcon name="i-tabler-lock" :size="14" mode="svg" aria-hidden="true" /></span>
    <BlockActions compact :block="block" :disabled="disabled"
      :can-move-up="index > 0 && !siblings[index - 1]?.locked"
      :can-move-down="index < siblings.length - 1 && !siblings[index + 1]?.locked"
      @move="(id, direction) => emit('move', id, direction)" @duplicate="emit('duplicate', $event)"
      @visibility="emit('visibility', $event)" @lock="emit('lock', $event)" @remove="emit('remove', $event)" />
  </article>
  <div v-if="LAYOUTS[block.type]" v-show="!collapsed" class="nested-children">
    <BuilderTree :blocks="children" :parent-id="block.id" :disabled="disabled || block.locked" :selected-id="selectedId" :depth="depth + 1" @select="emit('select', $event)" @move="(id, direction) => emit('move', id, direction)" @duplicate="emit('duplicate', $event)" @visibility="emit('visibility', $event)" @lock="emit('lock', $event)" @remove="emit('remove', $event)" />
  </div>
</template>
<style scoped>
.builder-block { display:flex; align-items:center; gap:var(--editor-space-1); min-height:var(--editor-control-height); padding:3px 6px; border:1px solid transparent; border-bottom-color:var(--editor-border); border-radius:0; background:transparent; cursor:pointer; min-width:0; }
.builder-block:hover { border-radius:var(--editor-radius-sm); background:var(--editor-canvas); }
.builder-block.selected { border-color:transparent; border-radius:var(--editor-radius-sm); background:var(--editor-selected); box-shadow:inset 3px 0 var(--editor-selected-border); }
.block-hidden { opacity:.6; border-bottom-style:dashed; }
.block-locked { box-shadow:inset 2px 0 var(--editor-ink-soft); }
.drag-handle { cursor:grab; touch-action:none; }
.drag-handle:disabled { cursor:not-allowed; }
.compact-tree-control { box-sizing:border-box; flex:0 0 22px; width:22px; min-width:22px; padding:2px; }
.block-icon { display:grid; place-items:center; flex:0 0 22px; height:22px; border-radius:var(--editor-radius-sm); background:var(--editor-canvas); color:var(--editor-ink); font-size:12px; }
.block-info { min-width:0; min-height:28px; flex:1; display:flex; flex-direction:column; justify-content:center; text-align:left; }
.block-type { display:-webkit-box; font-size:13px; line-height:1.25; color:var(--editor-ink); min-width:0; overflow:hidden; overflow-wrap:normal; word-break:normal; hyphens:auto; -webkit-box-orient:vertical; -webkit-line-clamp:2; }
.block-summary { font-size:12px; color:var(--editor-ink-soft); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.state-indicator { flex-shrink:0; color:var(--editor-ink-soft); font-size:11px; }
.nested-children { margin-left:8px; padding-left:4px; border-left:1px solid var(--editor-border); }
.nested-children :deep(.block-icon) { display:none; }
@media (hover:hover) and (pointer:fine) {
  .builder-block :deep(.block-actions--compact > summary) { opacity:0; transition:opacity .12s ease; }
  .builder-block:hover :deep(.block-actions--compact > summary),
  .builder-block:focus-within :deep(.block-actions--compact > summary),
  .builder-block.selected :deep(.block-actions--compact > summary),
  .builder-block :deep(.block-actions--compact[open] > summary) { opacity:1; }
}
@media (prefers-reduced-motion: reduce) {
  .builder-block :deep(.block-actions--compact > summary) { transition:none; }
}
@media (pointer: coarse) {
  .builder-block { min-height:44px; }
  .compact-tree-control { flex-basis:36px; width:36px; min-width:36px; min-height:36px; }
}
</style>
