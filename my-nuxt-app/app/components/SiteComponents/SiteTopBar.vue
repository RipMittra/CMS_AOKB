<script setup>
defineProps({ accessible: Boolean })
defineEmits(['toggle-accessible'])
</script>
<template><div class="top-bar"><div class="container top-bar-content">
  <span class="official-label"><span class="status-dot" aria-hidden="true"></span>Официальный сайт</span>
  <button class="accessibility-toggle" type="button" :aria-pressed="accessible" @click="$emit('toggle-accessible')">
    <span aria-hidden="true"><UIcon name="i-tabler-eye" :size="18" mode="svg" aria-hidden="true" /></span> {{ accessible ? 'Обычная версия' : 'Версия для слабовидящих' }}
  </button>
</div></div></template>
