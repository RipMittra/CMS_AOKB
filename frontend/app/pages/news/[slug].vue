<script setup>
import SiteBreadcrumbs from '~/components/site/SiteBreadcrumbs.vue'
import NewsArticle from '~/components/Blocks/domain/news/NewsArticle.vue'
import { localNewsArchive } from '~/shared/news.js'

definePageMeta({ key: route => route.path })

const route = useRoute()
const items = await usePublicNews()
const articleUrl = localNewsArchive + route.params.slug + '/'
const item = computed(() => items.value.find(entry => entry.articleUrl === articleUrl))
if (!item.value) {
  throw createError({ statusCode: 404, statusMessage: 'Новость не найдена' })
}

const breadcrumbs = computed(() => [
  { title: 'Главная', path: '/' },
  { title: 'Все новости', path: { path: localNewsArchive, hash: '#news-' + route.params.slug } },
  { title: item.value?.title || 'Новость' },
])
useSeoMeta({ title: () => item.value.title })
useHead({ link: [{ rel: 'canonical', href: articleUrl }] })
</script>

<template>
  <div class="section-body">
    <SiteBreadcrumbs :items="breadcrumbs" />
    <NewsArticle :item="item" />
  </div>
</template>
