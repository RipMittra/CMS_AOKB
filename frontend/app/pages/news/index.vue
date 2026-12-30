<script setup>
import SiteBreadcrumbs from '~/components/site/SiteBreadcrumbs.vue'
import News from '~/components/Blocks/domain/news/News.vue'
import PageRenderer from '~/components/rendering/PageRenderer.vue'
import { withNews } from '~/shared/newsBlocks.js'
import { toEditorBlocks } from '~/shared/pageDocument.js'

const { data: publication, error } = await useFetch('/_cms-public/page', {
  query: { path: '/news/' }, key: 'public-news-archive-page', retry: 0,
})
if (error.value && error.value.statusCode !== 404) {
  throw createError({ statusCode: 503, statusMessage: 'Страница временно недоступна' })
}

const breadcrumbs = computed(() => publication.value?.breadcrumbs ?? [
  { title: 'Главная', path: '/' }, { title: publication.value?.title || 'Все новости' },
])
const items = await usePublicNews()
const blocks = computed(() => publication.value
  ? withNews(toEditorBlocks(publication.value.content), items.value)
  : [])
useSeoMeta({ title: () => publication.value?.seo_title || publication.value?.title || 'Все новости' })
</script>

<template>
  <div class="section-body">
    <SiteBreadcrumbs :items="breadcrumbs" />
    <PageRenderer v-if="publication" :blocks="blocks" />
    <div v-else class="container"><News archive :settings="{ items }" /></div>
  </div>
</template>
