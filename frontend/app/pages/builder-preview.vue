<script setup>
import BuilderPreviewFrame from '~/components/builder/preview/BuilderPreviewFrame.vue'

definePageMeta({
  middleware: 'cms-preview', ssr: false,
})
</script>

<template>
  <ClientOnly>
    <BuilderPreviewFrame />
  </ClientOnly>
</template>
