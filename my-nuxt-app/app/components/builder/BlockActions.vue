<script setup>
import { inject, ref } from 'vue'
import { EDITOR_TOOLTIPS } from '../../shared/editorHints.js'

defineProps({ block: Object, canMoveUp: Boolean, canMoveDown: Boolean, disabled: Boolean, compact: Boolean })
const emit = defineEmits(['move', 'duplicate', 'visibility', 'lock', 'remove'])
const disclosure = ref(null)
const trigger = ref(null)
const openMoveDialog = inject('openBlockMoveDialog')

function close() {
  if (!disclosure.value?.open) return
  trigger.value?.focus()
  disclosure.value.open = false
}

function run(command, ...args) {
  close()
  emit(command, ...args)
}
</script>

<template>
  <details ref="disclosure" class="block-actions" :class="{ 'block-actions--compact': compact }" :inert="disabled" @click.stop
    @focusout="disclosure && !disclosure.contains($event.relatedTarget) && (disclosure.open = false)"
    @keydown.esc.stop.prevent="close">
    <UTooltip v-if="compact" :text="EDITOR_TOOLTIPS.blockActions">
      <summary ref="trigger" class="editor-button editor-button--compact editor-button--quiet editor-button--icon" aria-label="Действия с блоком">
        <UIcon name="i-tabler-dots" :size="16" mode="svg" aria-hidden="true" />
      </summary>
    </UTooltip>
    <summary v-else ref="trigger" class="editor-button editor-button--compact editor-button--quiet" aria-label="Действия с блоком">
      <UIcon name="i-tabler-dots" :size="16" mode="svg" aria-hidden="true" />
      <span>Действия с блоком</span>
    </summary>
    <div class="action-list" :class="{ 'align-end': compact }">
      <button type="button" class="editor-button editor-button--quiet" :disabled="block.locked || !canMoveUp" @click="run('move', block.id, -1)"><UIcon name="i-tabler-arrow-up" :size="15" mode="svg" aria-hidden="true" />Переместить вверх</button>
      <button type="button" class="editor-button editor-button--quiet" :disabled="block.locked || !canMoveDown" @click="run('move', block.id, 1)"><UIcon name="i-tabler-arrow-down" :size="15" mode="svg" aria-hidden="true" />Переместить вниз</button>
      <button type="button" class="editor-button editor-button--quiet" :disabled="block.locked" @click="close(); openMoveDialog(block.id)">Переместить в контейнер…</button>
      <button type="button" class="editor-button editor-button--quiet" :disabled="block.locked" @click="run('duplicate', block.id)"><UIcon name="i-tabler-copy" :size="15" mode="svg" aria-hidden="true" />Дублировать</button>
      <button type="button" class="editor-button editor-button--quiet" @click="run('visibility', block.id)"><UIcon :name="block.hidden ? 'i-tabler-eye' : 'i-tabler-eye-off'" :size="15" mode="svg" aria-hidden="true" />{{ block.hidden ? 'Показать' : 'Скрыть' }}</button>
      <button type="button" class="editor-button editor-button--quiet" @click="run('lock', block.id)"><UIcon :name="block.locked ? 'i-tabler-lock-open' : 'i-tabler-lock'" :size="15" mode="svg" aria-hidden="true" />{{ block.locked ? 'Разблокировать' : 'Заблокировать' }}</button>
      <button type="button" class="editor-button editor-button--quiet editor-button--danger" :disabled="block.locked" @click="run('remove', block.id)"><UIcon name="i-tabler-trash" :size="15" mode="svg" aria-hidden="true" />Удалить</button>
    </div>
  </details>
</template>

<style scoped>
.block-actions { position:relative; }
summary { list-style:none; }
summary::-webkit-details-marker { display:none; }
.block-actions > summary { cursor:pointer; }
.action-list { position:absolute; inset-inline-start:0; top:100%; z-index:30; width:190px; padding:var(--editor-space-1); border:1px solid var(--editor-border); background:var(--editor-surface); box-shadow:var(--editor-shadow-menu); border-radius:var(--editor-radius-md); }
.action-list.align-end { inset-inline-start:auto; inset-inline-end:0; }
.action-list button { width:100%; justify-content:flex-start; text-align:left; }
</style>
