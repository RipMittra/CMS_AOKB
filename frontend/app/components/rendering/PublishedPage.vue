<script setup>
import PageRenderer from './PageRenderer.vue'
import VisitorReviews from '../site/VisitorReviews.vue'
import { hasNews, homeNewsItems, withNews } from '../../shared/newsBlocks.js'
import { toEditorBlocks } from '../../shared/pageDocument.js'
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
  <article v-if="publication" class="published-page" :class="{ 'employee-profile-page': /^\/specialists\/[^/]+\/?$/.test(route.path) }" :data-publication-version="publication.publication_version">
    <NuxtLink v-if="/^\/services\/[^/]+\/?$/.test(route.path)" :to="serviceBack" class="service-back">К списку услуг</NuxtLink>
    <NuxtLink v-if="/^\/specialists\/[^/]+\/?$/.test(route.path)" :to="employeeBack" class="service-back">Все специалисты</NuxtLink>
    <div v-if="isAbout" class="container review-entry">
      <NuxtLink v-if="reviewSettings?.placement !== publication.path" :to="reviewSettings?.placement || '/about/reviews/'" class="review-entry-button">Читать и оставлять отзывы</NuxtLink>
      <a v-else href="#reviews" class="review-entry-button">Читать и оставлять отзывы</a>
    </div>
    <PageRenderer :blocks="blocks" />
    <VisitorReviews v-if="reviewSettings?.placement === publication.path" embedded :policy="reviewSettings.policy" />
  </article>
</template>
<style scoped>
.service-back {display:inline-block;margin:16px 0;color:var(--brand-orange-dark,#a74400);text-decoration:underline}
.published-page { min-width: 0; }
.review-entry { padding-block-start: 1rem; }
.review-entry-button { display: inline-flex; align-items: center; min-height: 44px; padding: .6rem 1rem; border-radius: 6px; background: var(--brand-orange, #ff6900); color: var(--brand-graphite-dark, #252d37); font-weight: 650; }
</style>
