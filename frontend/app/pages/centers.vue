<script setup lang="ts">
import PublishedPage from '../components/PublishedPage.vue'

definePageMeta({
  key: route => route.path,
})
</script>

<template>
  <PublishedPage />
</template>
