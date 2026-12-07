<script setup lang="ts">
import CmsWorkspace from '~/components/builder/CmsWorkspace.vue'

definePageMeta({
  ssr: false,
})
</script>

<template>
  <ClientOnly>
    <CmsWorkspace />
  </ClientOnly>
</template>
