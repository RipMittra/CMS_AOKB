<script setup>
defineProps({
  index: { type: Number, required: true },
  count: { type: Number, required: true },
  minimum: { type: Number, default: 0 },
  removeLabel: { type: String, default: 'Удалить' },
})
const emit = defineEmits(['move', 'remove'])
</script>

<template>
  <div class="collection-actions" role="group" aria-label="Действия с записью">
    <button class="editor-button editor-button--compact" type="button" :disabled="index === 0"
      aria-label="Переместить запись выше" @click="emit('move', -1)">↑</button>
    <button class="editor-button editor-button--compact" type="button" :disabled="index >= count - 1"
      aria-label="Переместить запись ниже" @click="emit('move', 1)">↓</button>
    <button class="editor-button editor-button--compact editor-button--danger" type="button"
      :disabled="count <= minimum" @click="emit('remove')">{{ removeLabel }}</button>
  </div>
</template>

<style scoped>
.collection-actions { display:flex; flex-wrap:wrap; gap:4px; }
</style>
