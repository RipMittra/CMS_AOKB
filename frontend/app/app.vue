<!-- app.vue -->
<script setup>
import SiteShell from './components/site/SiteShell.vue'

const route = useRoute()
const isEditor = computed(() => ['/builder','/builder/','/builder-preview','/builder-preview/','/preview','/preview/'].includes(route.path))
</script>

<template>
  <UApp>
    <NuxtRouteAnnouncer />
    <NuxtPage v-if="isEditor" />
    <SiteShell v-else class="public-site">
      <NuxtPage />
    </SiteShell>
  </UApp>
</template>

