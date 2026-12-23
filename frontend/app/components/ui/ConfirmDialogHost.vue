<script setup>
import { ref, watch, nextTick, onBeforeUnmount } from 'vue'
import { useConfirmDialog } from '../../composables/useConfirmDialog.js'
const { request } = useConfirmDialog()
const dialog = ref(null)
function finish(value) {
  if (!request.value) return
  dialog.value?.close()
  window.dispatchEvent(new CustomEvent('cms-confirm-result', { detail:value }))
}
watch(request, async value => { if(value){ await nextTick(); if(request.value && !dialog.value?.open) dialog.value?.showModal() } })
onBeforeUnmount(()=>finish(false))
</script>
<template>
  <Teleport to="body">
    <dialog ref="dialog" class="cms-confirm-dialog" aria-labelledby="cms-confirm-title" @cancel.prevent="finish(false)" @close="finish(false)">
      <h2 id="cms-confirm-title">Подтвердите действие</h2>
      <p>{{ request }}</p>
      <footer><button type="button" autofocus @click="finish(false)">Отмена</button><button type="button" class="cms-confirm-primary" @click="finish(true)">Подтвердить</button></footer>
    </dialog>
  </Teleport>
</template>
