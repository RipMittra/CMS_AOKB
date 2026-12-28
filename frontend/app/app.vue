<!-- app.vue -->
<script setup>
import ConfirmDialogHost from './components/ui/ConfirmDialogHost.vue'
import NotificationHost from './components/ui/NotificationHost.vue'
import SiteShell from './components/site/SiteShell.vue'
import CookieNotice from './components/site/CookieNotice.vue'

const route = useRoute()
const isEditor = computed(() => ['/builder','/builder/','/builder-preview','/builder-preview/','/preview','/preview/'].includes(route.path))
</script>

<template>
  <UApp>
    <NuxtRouteAnnouncer />
    <ClientOnly><NotificationHost /><ConfirmDialogHost /></ClientOnly>
    <NuxtPage v-if="isEditor" />
    <SiteShell v-else class="public-site">
      <NuxtPage />
      <ClientOnly>
        <CookieNotice v-if="route.name !== 'employee-preview'" />
      </ClientOnly>
    </SiteShell>
  </UApp>
</template>

