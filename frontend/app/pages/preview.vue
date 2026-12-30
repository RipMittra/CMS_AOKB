<script setup lang="ts">
import PreviewView from '~/components/builder/preview/PreviewView.vue';
import CmsWorkspace from '~/components/cms/CmsWorkspace.vue'
import SavedPagePreview from '~/components/builder/preview/SavedPagePreview.vue'

const route = useRoute()

definePageMeta({
  middleware: 'cms-preview', ssr: false,
})
</script>

<template>
  <ClientOnly>
    <CmsWorkspace>
      <SavedPagePreview v-if="route.query.saved !== undefined" :key="String(route.query.saved)" />
      <PreviewView v-else />
    </CmsWorkspace>
  </ClientOnly>
</template>
