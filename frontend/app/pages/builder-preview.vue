<script setup>
import BuilderPreviewFrame from '~/components/builder/preview/BuilderPreviewFrame.vue'

definePageMeta({
  ssr: false,
})
</script>

<template>
  <ClientOnly>
    <BuilderPreviewFrame />
  </ClientOnly>
</template>
