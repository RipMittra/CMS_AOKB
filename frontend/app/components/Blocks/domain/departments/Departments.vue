<script setup>
import RichTextContent from '../../../ui/RichTextContent.vue'
defineProps({
  settings: { type: Object, default: () => ({}) },
})
</script>

<template>
  <section class="simple-section">
    <span class="eyebrow">СТРУКТУРА БОЛЬНИЦЫ</span>
    <h2>{{ settings.title }}</h2>
    <RichTextContent class="section-description" :html="settings.descriptionHtml" :plain="settings.description" />
  </section>
</template>

<style scoped>
.eyebrow { display: block; margin-bottom: 14px; color: #176b91; font-size: 12px; font-weight: bold; letter-spacing: 1.5px; }
h2 { margin: 0 0 10px; color: #173d59; font-size: 30px; font-weight: 400; line-height: 1.3; }
.section-description { max-width: 760px; margin: 0 0 22px; color: #627e93; }
</style>
