<script setup>
import { tabKey, publicId } from '~/shared/publicUrls.js'
import PageRenderer from './PageRenderer.vue'
import VisitorReviews from '../site/VisitorReviews.vue'
import { hasNews, homeNewsItems, withNews } from '../../shared/newsBlocks.js'
import { toEditorBlocks } from '../../shared/pageDocument.js'
import { tabQueryKey } from '../../shared/contentNavigation.js'
const route = useRoute()
const employeeBack = computed(() => ({path:'/specialists/',query:Object.fromEntries(['q','department','offset'].filter(key=>typeof route.query[key]==='string').map(key=>[key,route.query[key]]))}))
const serviceBack = computed(() => ({path:'/services/',query:Object.fromEntries(['service_q','service_category','service_location','service_offset','service_conditions'].filter(key=>typeof route.query[key]==='string').map(key=>[key,route.query[key]]))}))
const path = computed(() => route.path)
const isAbout = computed(() => /^\/about\/?$/.test(route.path))
const { data: reviewSettings } = await useFetch('/api/public/reviews/settings/', { key: 'public-review-settings', retry: 0 })
const {data:publication,error} = await useFetch('/_cms-public/page',{
  query:{path},key:`public-page:${route.path}`,retry:0,
})
if (error.value) throw createError({statusCode:error.value.statusCode || 503,
  statusMessage:error.value.statusCode===404 ? 'Страница не найдена' : 'Страница временно недоступна'})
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
  <article v-if="publication" class="published-page" :class="{ 'about-overview': isAbout, 'employee-profile-page': /^\/specialists\/[^/]+\/?$/.test(route.path) }" :data-publication-version="publication.publication_version">
    <PageRenderer :blocks="blocks">
      <template #after-first>
        <NuxtLink v-if="/^\/services\/[^/]+\/?$/.test(route.path)" :to="serviceBack" class="container service-back">К списку услуг</NuxtLink>
        <NuxtLink v-if="/^\/specialists\/[^/]+\/?$/.test(route.path)" :to="employeeBack" class="container service-back">Все специалисты</NuxtLink>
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
.service-back {display:block;margin-bottom:16px;color:var(--brand-orange-dark,#a74400);text-decoration:underline}
.published-page { min-width: 0; }
.review-entry { padding-block: 8px; }
</style>
