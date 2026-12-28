<script setup lang="ts">
import PreviewView from '~/components/builder/preview/PreviewView.vue';
import CmsWorkspace from '~/components/cms/CmsWorkspace.vue'

definePageMeta({
  middleware: 'cms-preview', ssr: false,
})
</script>

<template>
  <ClientOnly>
    <CmsWorkspace><PreviewView /></CmsWorkspace>
  </ClientOnly>
</template>
