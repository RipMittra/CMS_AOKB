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

<style>
@media (prefers-reduced-motion: no-preference) {
  html:has(.public-site .preview-page > main > [data-render-block]) {
    scroll-snap-type: y proximity;
  }

  .public-site > .site-header,
  .public-site .preview-page > main > [data-render-block],
  .public-site > .hospital-footer {
    scroll-snap-align: start;
  }
}
</style>
