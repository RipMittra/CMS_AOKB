<script setup lang="ts">
import PreviewView from '~/components/views/PreviewView.vue';
import CmsWorkspace from '~/components/builder/CmsWorkspace.vue'

definePageMeta({
  ssr: false,
})
</script>

<template>
  <ClientOnly>
    <CmsWorkspace><PreviewView /></CmsWorkspace>
  </ClientOnly>
</template>
