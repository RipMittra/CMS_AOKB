<script setup>
import { inject, computed, nextTick, ref } from 'vue'
import { getInsertableBlocks } from '../../../shared/blocks/palette.js'
import { MAX_BLOCK_DEPTH } from '../../../shared/blocks/tree.js'
import { getLayoutDefinition } from '../../../shared/blocks/layouts.js'
import { BLOCK_CATEGORIES, blockCategory, blockIcon, matchesBlockSearch } from '../../../shared/editorDesign.js'
const props = defineProps({ parentId: { default: null }, index: Number, depth: Number, siblings: Array, disabled: Boolean, label: String })
const commands = inject('builderCommands')
const open = ref(false), over = ref(false)
const trigger = ref(null)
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
  searchInput.value?.focus()
}
function closeMenu() {
  open.value = false
  trigger.value?.focus()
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
  <div class="insert-zone" :class="{ over, 'is-prominent': label || !siblings.length, 'is-open': open }" @keydown.esc.stop.prevent="closeMenu" @focusout="!$event.currentTarget.contains($event.relatedTarget) && (open = false)" @dragover.prevent.stop="over = !disabled" @dragleave="over = false" @drop.prevent.stop="drop">
    <button ref="trigger" class="editor-button editor-button--compact insert-trigger" type="button" :disabled="disabled" :aria-expanded="open" :aria-label="label || 'Добавить блок'" @click="open ? closeMenu() : openMenu()">
      <UIcon name="i-tabler-plus" :size="15" mode="svg" aria-hidden="true" />
      <span v-if="label || !siblings.length">{{ label || 'Добавить блок' }}</span>
    </button>
    <div v-if="open && !disabled" class="insert-choices">
      <input ref="searchInput" v-model="search" type="search" aria-label="Поиск блока для вставки" placeholder="Найти блок…" autocomplete="off" />
      <div v-if="groups.length" class="insert-results">
        <div v-for="group in groups" :key="group.title" class="insert-group" role="group" :aria-label="group.title">
          <span>{{ group.title }}</span>
          <button v-for="item in group.items" :key="item.type" class="editor-button editor-button--compact" type="button" @click="commands.insert(item.type, parentId, index); closeMenu()"><UIcon :name="blockIcon(item.type)" :size="15" mode="svg" aria-hidden="true" />{{ item.title }}</button>
        </div>
      </div>
      <p v-else role="status">{{ choices.length ? 'Ничего не найдено' : 'Сюда нельзя добавить блок' }}</p>
    </div>
  </div>
</template>
<style scoped>
.insert-zone { position:relative; min-height:16px; border-radius:4px; }
.insert-zone.over { background:var(--editor-selected); box-shadow:inset 0 0 0 2px var(--editor-selected-border); }
.insert-trigger { opacity:0; pointer-events:none; position:absolute; top:0; left:8px; }
.insert-zone .insert-trigger { box-sizing:border-box; width:20px; height:16px; min-height:16px; padding:0; }
.insert-zone:hover .insert-trigger, .insert-zone:focus-within .insert-trigger,
.is-prominent .insert-trigger, .is-open .insert-trigger { opacity:1; pointer-events:auto; }
.insert-zone.over .insert-trigger { visibility:hidden; pointer-events:none; }
.is-prominent, .is-open { padding:4px; }
.is-prominent .insert-trigger, .is-open .insert-trigger { position:static; width:auto; height:auto; min-height:28px; padding:3px 6px; }
@media (hover:none) {
  .insert-zone { min-height:28px; }
  .insert-trigger { opacity:1; pointer-events:auto; }
}
.insert-choices { display:grid; gap:6px; padding:var(--editor-space-2); }
.insert-choices input { width:100%; min-width:0; padding:6px 8px; border:1px solid var(--editor-border); border-radius:var(--editor-radius-sm); }
.insert-results { display:grid; gap:6px; max-height:240px; overflow:auto; }
.insert-group { display:flex; flex-wrap:wrap; gap:4px; }
.insert-group > span { flex-basis:100%; }
.insert-group > span,.insert-choices p { color:var(--editor-ink-soft); font-size:12px; }
</style>
