<script setup>
import { inject, ref, onBeforeUnmount, watch, useId } from 'vue'
import { EDITOR_TOOLTIPS } from '../../shared/editorHints.js'

const props = defineProps({ block: Object, canMoveUp: Boolean, canMoveDown: Boolean, disabled: Boolean, compact: Boolean })
const emit = defineEmits(['move', 'duplicate', 'visibility', 'lock', 'remove'])
const menu = ref(null)
const menuId = useId()
const trigger = ref(null)
const expanded = ref(false)
const openMoveDialog = inject('openBlockMoveDialog')

function positionMenu() {
  const panel = menu.value
  const anchor = trigger.value
  if (!panel || !anchor || !expanded.value) return
  const rect = anchor.getBoundingClientRect()
  const width = Math.min(248, window.innerWidth - 16)
  panel.style.width = `${width}px`
  panel.style.maxHeight = `${Math.max(80, window.innerHeight - 16)}px`
  const height = panel.getBoundingClientRect().height
  const left = Math.max(8, Math.min(props.compact ? rect.right - width : rect.left, window.innerWidth - width - 8))
  const top = rect.bottom + height + 4 <= window.innerHeight - 8
    ? rect.bottom + 4
    : Math.max(8, Math.min(rect.top - height - 4, window.innerHeight - height - 8))
  panel.style.left = `${left}px`
  panel.style.top = `${top}px`
}
function onScroll(event) {
  if (event.target instanceof Node && menu.value?.contains(event.target)) return
  close(false)
}
function stopTracking() {
  if (typeof window === 'undefined') return
  window.removeEventListener('resize', positionMenu)
  window.removeEventListener('scroll', onScroll, true)
}
function onToggle(event) {
  expanded.value = event.newState === 'open'
  if (expanded.value) {
    positionMenu()
    menu.value?.querySelector('button:not(:disabled)')?.focus({ preventScroll:true })
    window.addEventListener('resize', positionMenu)
    window.addEventListener('scroll', onScroll, true)
  } else stopTracking()
}
function close(restoreFocus = true) {
  if (!menu.value?.matches(':popover-open')) return
  menu.value.hidePopover()
  expanded.value = false
  stopTracking()
  if (restoreFocus) trigger.value?.focus({ preventScroll:true })
}
function run(command, ...args) {
  close()
  emit(command, ...args)
}
watch(() => props.disabled, value => { if (value) close(false) })
onBeforeUnmount(stopTracking)
</script>

<template>
  <div class="block-actions" :class="{ 'block-actions--compact': compact, 'is-open': expanded }" :inert="disabled" @click.stop>
    <button ref="trigger" type="button" class="editor-button editor-button--compact editor-button--quiet block-action-trigger"
      :class="{ 'editor-button--icon': compact }" aria-label="Действия с блоком" :title="EDITOR_TOOLTIPS.blockActions"
      :aria-expanded="expanded" :popovertarget="menuId">
      <UIcon name="i-tabler-dots" :size="16" mode="svg" aria-hidden="true" />
      <span v-if="!compact">Действия с блоком</span>
    </button>
    <div ref="menu" :id="menuId" popover="auto" class="action-list" aria-label="Действия с блоком" @toggle="onToggle" @keydown.esc.stop.prevent="close()">
      <button type="button" class="editor-button editor-button--quiet" :disabled="block.locked || !canMoveUp" @click="run('move', block.id, -1)"><UIcon name="i-tabler-arrow-up" :size="15" mode="svg" aria-hidden="true" />Переместить вверх</button>
      <button type="button" class="editor-button editor-button--quiet" :disabled="block.locked || !canMoveDown" @click="run('move', block.id, 1)"><UIcon name="i-tabler-arrow-down" :size="15" mode="svg" aria-hidden="true" />Переместить вниз</button>
      <button type="button" class="editor-button editor-button--quiet" :disabled="block.locked" @click="close(); openMoveDialog(block.id)"><UIcon name="i-tabler-folder-symlink" :size="15" mode="svg" aria-hidden="true" />Переместить в контейнер…</button>
      <button type="button" class="editor-button editor-button--quiet" :disabled="block.locked" @click="run('duplicate', block.id)"><UIcon name="i-tabler-copy" :size="15" mode="svg" aria-hidden="true" />Дублировать</button>
      <button type="button" class="editor-button editor-button--quiet" @click="run('visibility', block.id)"><UIcon :name="block.hidden ? 'i-tabler-eye' : 'i-tabler-eye-off'" :size="15" mode="svg" aria-hidden="true" />{{ block.hidden ? 'Показать' : 'Скрыть' }}</button>
      <button type="button" class="editor-button editor-button--quiet" @click="run('lock', block.id)"><UIcon :name="block.locked ? 'i-tabler-lock-open' : 'i-tabler-lock'" :size="15" mode="svg" aria-hidden="true" />{{ block.locked ? 'Разблокировать' : 'Заблокировать' }}</button>
      <button type="button" class="editor-button editor-button--quiet editor-button--danger" :disabled="block.locked" @click="run('remove', block.id)"><UIcon name="i-tabler-trash" :size="15" mode="svg" aria-hidden="true" />Удалить</button>
    </div>
  </div>
</template>

<style scoped>
.block-actions { position:relative; flex-shrink:0; }
.block-action-trigger { cursor:pointer; }
.action-list {
  position:fixed; inset:auto; margin:0; box-sizing:border-box;
  width:248px; overflow:auto; overscroll-behavior:contain;
  padding:6px; border:1px solid var(--editor-border);
  background:var(--editor-surface); color:var(--editor-ink);
  box-shadow:var(--editor-shadow-menu); border-radius:var(--editor-radius-md);
}
.action-list:popover-open { display:grid; gap:2px; }
.action-list button { width:100%; min-height:34px; justify-content:flex-start; text-align:left; white-space:normal; gap:8px; }
.action-list button:last-child { border-top:1px solid var(--editor-border); }
.action-list button:focus-visible { outline:2px solid var(--editor-accent); outline-offset:-2px; }
</style>
