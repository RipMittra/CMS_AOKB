<script setup>
import { displayLinks } from '~/shared/publicUrls.js'
import SiteHeader from './SiteHeader.vue'
import SiteNavigation from './SiteNavigation.vue'
import SiteFooter from './SiteFooter.vue'
import { siteContactPresentation } from '~/shared/contactDirectory.js'
import { navigation, sectionMaterialPaths, sectionOverviewPaths } from '~/shared/siteNavigation.js'
const route = useRoute()
const { data: publishedPaths } = useLazyAsyncData('published-navigation-pages', async () => {
  const paths = [...Object.values(sectionOverviewPaths), ...Object.values(sectionMaterialPaths)]
  const resolved = await Promise.allSettled(paths.map(path =>
    $fetch('/_cms-public/page', { query: { path }, retry: 0 }).then(page => page.path),
  ))
  return resolved.flatMap(result => result.status === 'fulfilled' ? [result.value] : [])
}, { default: () => [] })
const { data: managedNavigation } = useFetch('/api/public/navigation/', { lazy: true, retry: 0 })
const menu = computed(() => displayLinks(managedNavigation.value?.menu) ?? navigation.map(item => {
  const path = sectionOverviewPaths[item.id]
  if (!item.groups) return item
  return {
    ...item,
    to: publishedPaths.value.includes(path) ? path : item.to,
    groups: item.groups.map(group => ({
      ...group,
      links: group.links
        .filter(link => !link.publishedOnly || publishedPaths.value.includes(link.to))
        .map(link => publishedPaths.value.includes(link.localPath) ? { ...link, to: link.localPath } : link),
    })),
  }
}))
const { data: publishedBlocks } = usePublishedContacts()
const presentation = computed(() => siteContactPresentation(publishedBlocks.value))
const address = computed(() => presentation.value.address)
const contacts = computed(() => presentation.value.contacts)
const accessible = ref(false)
onMounted(() => { try { accessible.value = sessionStorage.getItem('aokb:accessible') === 'true' } catch {} })
function toggleAccessible() {
  accessible.value = !accessible.value
  try { sessionStorage.setItem('aokb:accessible', String(accessible.value)) } catch {}
}
</script>
<template>
  <div class="site-shell" :class="{ 'accessible-mode': accessible }">
    <a href="#site-content" class="skip-link">Перейти к содержимому</a>
    <SiteHeader :contacts="contacts.filter(contact => contact.inHeader)" :address="address" :accessible="accessible" @toggle-accessible="toggleAccessible" /><SiteNavigation :menu="menu" />
    <div id="site-content" :class="{ 'section-page': route.path !== '/' }" tabindex="-1">
      <slot />
    </div>
    <SiteFooter :contacts="contacts.filter(contact => contact.inFooter)" :address="address" :menu="menu" />
  </div>
</template>
