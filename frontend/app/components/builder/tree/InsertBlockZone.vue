<script setup>
import { inject, computed, nextTick, ref, watch } from 'vue'
import { getInsertableBlocks } from '../../../shared/blocks/palette.js'
import { MAX_BLOCK_DEPTH } from '../../../shared/blocks/tree.js'
import { getLayoutDefinition } from '../../../shared/blocks/layouts.js'
import { BLOCK_CATEGORIES, blockCategory, blockIcon, matchesBlockSearch } from '../../../shared/editorDesign.js'
const props = defineProps({ parentId: { default: null }, index: Number, depth: Number, siblings: Array, disabled: Boolean, label: String })
const prominent = computed(() => Boolean(props.label || !props.siblings.length))
const insertLabel = computed(() => props.label || (!props.siblings.length
  ? 'Добавить блок'
  : props.index === 0 ? 'Добавить блок в начало списка' : 'Добавить блок после блока №' + props.index))
const commands = inject('builderCommands')
const open = ref(false), over = ref(false)
const trigger = ref(null)
const dialog = ref(null)
watch(() => props.disabled, disabled => { if (disabled && open.value) closeMenu() })
const search = ref('')
const searchInput = ref(null)
const choices = computed(() => getInsertableBlocks(true).filter(b => (props.parentId ? commands.allowed(props.parentId)?.includes(b.type) : !['catalogEntry','catalogDetail'].includes(b.type)) && !(props.depth >= MAX_BLOCK_DEPTH && getLayoutDefinition(b.type))))
const groups = computed(() => {
  const filtered = choices.value.filter(block => matchesBlockSearch(block, search.value))
  return BLOCK_CATEGORIES.map(title => ({ title, items: filtered.filter(block => blockCategory(block.type) === title) }))
    .filter(group => group.items.length)
})
async function openMenu() {
  if (props.disabled) return
  search.value = ''
  open.value = true
  await nextTick()
  dialog.value?.showModal()
  searchInput.value?.focus()
}
function closeMenu() {
  dialog.value?.close()
  open.value = false
  trigger.value?.focus({ preventScroll: true })
}
function choose(type) {
  if (props.disabled || !choices.value.some(item => item.type === type)) return
  closeMenu()
  commands.insert(type, props.parentId, props.index)
}
defineExpose({ openMenu })
function drop(event) {
  over.value = false
  if (props.disabled) return
  const id = event.dataTransfer.getData('application/x-aokb-id')
  const type = event.dataTransfer.getData('application/x-aokb-type')
  if (id) {
    const from = props.siblings.findIndex(b => b.id === id)
    commands.move(id, props.parentId, props.index - (from >= 0 && from < props.index ? 1 : 0))
  } else if (type) commands.insert(type, props.parentId, props.index)
}
</script>
<template>
  <div class="insert-zone" :class="{ over, 'is-prominent': prominent, 'is-open': open }" @dragover.prevent.stop="over = !disabled" @dragleave="over = false" @drop.prevent.stop="drop">
    <button ref="trigger" class="insert-trigger" :class="{ 'editor-button editor-button--compact': prominent }" type="button" :disabled="disabled" :aria-expanded="open" :aria-label="insertLabel" aria-haspopup="dialog" @click="open ? closeMenu() : openMenu()">
      <UIcon name="i-tabler-plus" :size="15" mode="svg" aria-hidden="true" />
      <span v-if="prominent">{{ label || 'Добавить блок' }}</span>
    </button>
    <dialog v-if="open" ref="dialog" class="insert-choices" aria-label="Добавить блок"
      @cancel.prevent="closeMenu" @click.self="closeMenu" @keydown.esc.stop.prevent="closeMenu" @keydown.stop>
      <div class="picker-body">
        <div class="picker-header">
          <strong>Добавить блок</strong>
          <button type="button" aria-label="Закрыть" @click="closeMenu">
            <UIcon name="i-tabler-x" mode="svg" :size="20" aria-hidden="true" />
          </button>
        </div>
        <input ref="searchInput" v-model="search" type="search" aria-label="Поиск блока для вставки" placeholder="Найти блок…" autocomplete="off" />
        <div v-if="groups.length" class="insert-results">
          <div v-for="group in groups" :key="group.title" class="insert-group" role="group" :aria-label="group.title">
            <span>{{ group.title }}</span>
            <button v-for="item in group.items" :key="item.type" class="picker-item" type="button" @click="choose(item.type)"><UIcon :name="blockIcon(item.type)" :size="15" mode="svg" aria-hidden="true" />{{ item.title }}</button>
          </div>
        </div>
        <p v-else role="status">{{ choices.length ? 'Ничего не найдено' : 'Сюда нельзя добавить блок' }}</p>
      </div>
    </dialog>
  </div>
</template>
<style scoped>
.insert-zone { min-width: 0; border-radius: 4px; }
.is-prominent { padding: 4px; }
.insert-zone:not(.is-prominent) > .insert-trigger {
  width: 100%;
  min-height: 16px;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  background: transparent;
  border: 0;
  color: var(--editor-ink);
  cursor: pointer;
}
.insert-zone:not(.is-prominent) > .insert-trigger::before,
.insert-zone:not(.is-prominent) > .insert-trigger::after {
  content: "";
  flex: 1;
  height: 1px;
  background: var(--editor-selected-border);
}
.insert-zone:not(.is-prominent) > .insert-trigger :deep(svg) {
  box-sizing: border-box;
  width: 16px;
  height: 16px;
  padding: 0;
  border: 1px solid var(--editor-selected-border);
  border-radius: 50%;
  background: var(--editor-selected);
}
.insert-trigger:disabled { opacity: .4; cursor: not-allowed; }
.insert-zone.over { background:var(--editor-selected); box-shadow:inset 0 0 0 2px var(--editor-selected-border); }
@media (hover: hover) and (pointer: fine) {
  .insert-zone:not(.is-prominent,.is-open,.over,:hover,:focus-within) > .insert-trigger { opacity: 0; }
}
@media (hover: none), (pointer: coarse) {
  .insert-zone:not(.is-prominent) > .insert-trigger { min-height: 44px; }
}
.insert-choices {
  width: min(660px, calc(100vw - 32px));
  max-width: none;
  max-height: none;
  margin: auto;
  padding: 0;
  border: 0;
  border-radius: 14px;
  background: var(--editor-surface, white);
  color: var(--editor-ink, #313b48);
  box-shadow: 0 16px 60px #15243333;
}
.insert-choices::backdrop { background: #18253480; }
.picker-body {
  display: grid;
  grid-template-rows: auto auto minmax(0, 1fr);
  height: min(620px, calc(100dvh - 32px));
  padding: clamp(12px, 3vw, 24px);
  gap: 14px;
}
.picker-header { display: flex; align-items: center; justify-content: space-between; font-size: 20px; }
.picker-header button { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 6px; cursor: pointer; }
.insert-choices input { width: 100%; min-width: 0; padding: 10px 12px; border: 1px solid var(--editor-border); border-radius: 8px; }
.insert-results { overflow: auto; overscroll-behavior: contain; padding: 5px; }
.insert-group { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 170px), 1fr)); gap: 8px; }
.insert-group + .insert-group { margin-top: 20px; }
.insert-group > span { grid-column: 1 / -1; color: var(--editor-ink-soft); font-size: 14px; font-weight: 600; }
.picker-item { display: flex; align-items: center; gap: 10px; min-height: 48px; padding: 10px; border: 1px solid var(--editor-border); border-radius: 8px; font-size: 14px; text-align: left; overflow-wrap: anywhere; cursor: pointer; }
.picker-item :deep(svg) { flex: none; }
.picker-item:hover, .picker-header button:hover { background: var(--editor-selected); border-color: var(--editor-selected-border); }
</style>
