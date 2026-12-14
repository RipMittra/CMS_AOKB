<script setup>
import RichTextContent from '../../../ui/RichTextContent.vue'
defineProps({
  settings: { type: Object, default: () => ({}) },
})
</script>

<template>
  <section class="simple-section">
    <h2>{{ settings.title }}</h2>
    <RichTextContent class="section-description" :html="settings.descriptionHtml" :plain="settings.description" />
  </section>
</template>

<style scoped>
h2 { margin: 0 0 10px; color: #173d59; font-size: 30px; font-weight: 400; line-height: 1.3; }
.section-description { max-width: 760px; margin: 0 0 22px; color: #627e93; }
</style>
