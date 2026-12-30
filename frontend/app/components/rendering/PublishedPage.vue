<script setup>
import SiteBreadcrumbs from '../site/SiteBreadcrumbs.vue'
import { employeeOrigin, employeeParents, pageBreadcrumbs } from '../../shared/breadcrumbs.js'
import { tabKey, publicId } from '~/shared/publicUrls.js'
import PageRenderer from './PageRenderer.vue'
import VisitorReviews from '../site/VisitorReviews.vue'
import { hasNews, homeNewsItems, withNews } from '../../shared/newsBlocks.js'
import { toEditorBlocks } from '../../shared/pageDocument.js'
import { tabQueryKey } from '../../shared/contentNavigation.js'
const route = useRoute()
const path = computed(() => route.path)
const isAbout = computed(() => /^\/about\/?$/.test(route.path))
const { data: reviewSettings } = await useFetch('/api/public/reviews/settings/', { key: 'public-review-settings', retry: 0 })
const {data:publication,error} = await useFetch('/_cms-public/page',{
  query:{path},key:`public-page:${route.path}`,retry:0,
})
if (error.value) throw createError({statusCode:error.value.statusCode || 503,
  statusMessage:error.value.statusCode===404 ? 'Страница не найдена' : 'Страница временно недоступна'})
provide('isContactsPage', computed(() => publication.value?.path === '/contacts/'))
const pageBlocks = computed(() => toEditorBlocks(publication.value.content))
// Keep old bookmarks working only after the V3 root has replaced the legacy page.
const legacyKey = tabQueryKey('topics-patients')
const oldAboutKey = tabQueryKey('topics-about')
const aboutBookmarks = new Map([
  ['about-management', ['/about/structure/', 'v3-structure', 'leaders']],
  ['about-documents', ['/about/documents/', 'v3-documents', 'licence']],
  ['about-media', ['/about/history/', 'v3-history', 'videos']],
  ['about-general', ['/about/', 'v3-about', 'about-general']],
])
const patientBookmarks = new Map([
  ['patients-admission', ['/patients/', 'v3-patients', 'admission']],
  ['patients-preparation', ['/patients/prevention/', 'v3-prevention', 'tests']],
  ['patients-rights', ['/patients/rights/', 'v3-rights', 'rights']],
  ['patients-useful', ['/patients/', 'v3-patients', 'info']],
])
function resolveBookmark() {
  if (isAbout.value && pageBlocks.value.some(block => block.id === 'v3-about')) {
    const old = route.query[oldAboutKey]
    // The old reviews link relies on a fragment, which is absent on the server.
    if (import.meta.server && old === 'about-media') return
    if (old === 'about-media' && route.hash === '#section-about-media-article-0')
      return navigateTo('/about/reviews/', { replace: true })
    const target = route.query[tabQueryKey('about-history-periods')]
      ? ['/about/history/', 'v3-history', 'chronicle']
      : aboutBookmarks.get(old)
    if (!target) return
    const [path, tab, panel] = target
    const query = { ...route.query, [tabKey(tab)]: publicId(panel) }
    delete query[oldAboutKey]
    return navigateTo({ path, query, hash: route.hash }, { replace: true })
  }
  const target = patientBookmarks.get(route.query[legacyKey])
  if (!target || !/^\/patients\/?$/.test(route.path) || !pageBlocks.value.some(b => b.id === 'v3-patients')) return
  const [path, tab, panel] = target
  const query = { ...route.query, [tabKey(tab)]: publicId(panel) }
  delete query[legacyKey]
  return navigateTo({ path, query, hash: route.hash }, { replace: true })
}
await resolveBookmark()
watch([() => route.query[legacyKey], () => route.query[oldAboutKey]], resolveBookmark)
if (/^\/employee\/?$/.test(route.path) && !publication.value.content.blocks.some(block => block.type === 'employees' && block.data?.displayMode === 'selected')) {
  throw createError({statusCode:503,statusMessage:'Общая страница сотрудника ожидает публикации обновлённого шаблона'})
}
// Share the public profile with the page block so the name needs no second request.
const profileId = computed(() => typeof route.query.id === 'string' && /^[1-9][0-9]{0,9}$/.test(route.query.id) ? route.query.id : '')
const profile = publication.value.path === '/employee/'
  ? useFetch(() => '/api/public/employees/' + (profileId.value || '0') + '/', {
      immediate: Boolean(profileId.value), watch: false, retry: 0,
    })
  : null
if (profile) {
  if (profileId.value) await profile
  provide('publicEmployeeProfile', profile)
  watch(profileId, id => {
    if (id) profile.execute({ dedupe: 'cancel' })
    else profile.clear()
  })
}
const origin = computed(() => profileId.value && employeeOrigin(route.query))
const parents = profile ? await useAsyncData(
  () => 'employee-parents:' + JSON.stringify([profileId.value, origin.value]),
  async () => {
    const source = origin.value
    const id = profileId.value
    if (!source) return []
    const page = await $fetch('/_cms-public/page', { query: { path: source.path }, retry: 0 })
    return employeeParents(page, toEditorBlocks(page.content), source, id)
  },
) : null
const breadcrumbs = computed(() => {
  const person = profile?.data.value
  const items = pageBreadcrumbs(publication.value, pageBlocks.value, route.query,
    person && String(person.id) === profileId.value ? person.name : '')
  return parents?.data.value?.length ? [...parents.data.value, items.at(-1)] : items
})
const { data: news } = hasNews(pageBlocks.value)
  ? await useFetch('/api/public/news/', { key: 'public-news-directory', retry: 0 })
  : { data: ref(null) }
const blocks = computed(() => withNews(pageBlocks.value, news.value?.items, route.path === '/' ? homeNewsItems(pageBlocks.value) : null))
useSeoMeta({title:()=>publication.value?.seo_title || publication.value?.title,
  description:()=>publication.value?.seo_description || '',
  ogTitle:()=>publication.value?.seo_title || publication.value?.title,
  ogDescription:()=>publication.value?.seo_description || ''})
useHead(()=>({link:[{rel:'canonical',href:publication.value?.path || route.path}]}))
</script>
<template>
  <article v-if="publication" class="published-page" :class="{ 'about-overview': isAbout, 'about-prose': isAbout || /^\/about\/history\/?$/.test(route.path), 'employee-profile-page': /^\/specialists\/[^/]+\/?$/.test(route.path) }" :data-publication-version="publication.publication_version">
    <SiteBreadcrumbs :items="breadcrumbs" />
    <PageRenderer :blocks="blocks">
      <template #after-first>
        <div v-if="isAbout" class="container review-entry">
          <NuxtLink v-if="reviewSettings?.placement !== publication.path" :to="reviewSettings?.placement || '/about/reviews/'" class="content-button">Читать и оставлять отзывы</NuxtLink>
          <a v-else href="#reviews" class="content-button">Читать и оставлять отзывы</a>
        </div>
      </template>
    </PageRenderer>
    <VisitorReviews v-if="reviewSettings?.placement === publication.path" embedded :policy="reviewSettings.policy" />
  </article>
</template>
<style scoped>
.published-page { min-width: 0; }
.about-prose :deep(.rich-text-content p:is([data-text-align="justify"], [style*="justify"])) {
  hyphens: auto;
}
@media (max-width: 1023px) {
  .about-prose :deep(.rich-text-content p:is([data-text-align="justify"], [style*="justify"])) {
    text-align: left !important;
  }
}
.review-entry { padding-block: 8px; }
</style>
