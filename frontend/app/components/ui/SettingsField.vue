<script setup lang="ts">
defineProps<{
  label: string
  hint?: string
  for?: string
}>()
</script>

<template>
  <div class="editor-fields">
    <label :for="for">{{ label }}</label>
    <slot />
    <small v-if="hint">{{ hint }}</small>
  </div>
</template>

<style scoped>
.editor-fields { display: flex; flex-direction: column; gap: 6px; margin-bottom: 10px; }
label { color: var(--aokb-ink); font-size: 13px; font-weight: 600; }
small { font-size: 11px; color: #627e93; }
</style>