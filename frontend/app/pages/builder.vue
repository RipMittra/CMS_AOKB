<script setup lang="ts">
import CmsWorkspace from '~/components/cms/CmsWorkspace.vue'

definePageMeta({
  ssr: false,
})
</script>

<template>
  <ClientOnly>
    <CmsWorkspace />
  </ClientOnly>
</template>
