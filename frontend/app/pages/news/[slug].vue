<script setup>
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

useSeoMeta({ title: () => item.value.title })
useHead({ link: [{ rel: 'canonical', href: articleUrl }] })
</script>

<template>
  <NewsArticle :item="item" />
</template>
