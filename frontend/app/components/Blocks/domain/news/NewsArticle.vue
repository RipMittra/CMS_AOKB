<script setup>
import RichTextContent from '~/components/ui/RichTextContent.vue'
import SafeImage from '~/components/ui/SafeImage.vue'
import { localNewsArchive, newsLink, newsPublication } from '~/shared/news.js'
import { EMPTY_RICH_TEXT } from '~/utils/sanitize'

const { item } = defineProps({ item: { type: Object, required: true } })

const publication = computed(() => newsPublication(item))
const body = computed(() => item.bodyHtml?.trim() === EMPTY_RICH_TEXT ? undefined : item.bodyHtml?.trim())
const source = computed(() => newsLink(item.linkUrl))
</script>

<template>
  <article class="news-article">
    <slot name="back"><NuxtLink :to="localNewsArchive">Все новости</NuxtLink></slot>
    <h1>{{ item.title || 'Новость' }}</h1>
    <div v-if="publication.dateLabel || item.category" class="article-meta">
      <time v-if="publication.dateLabel" :datetime="publication.datetime">{{ publication.dateLabel }}</time>
      <span v-if="item.category">{{ item.category }}</span>
    </div>
    <SafeImage v-if="item.image" :src="item.image" alt="" />
    <RichTextContent
      :html="body || item.descriptionHtml"
      :plain="body ? undefined : item.description"
    />
    <NuxtLink v-if="source && source.replace(/\/$/, '') !== item.articleUrl?.replace(/\/$/, '')" :to="source">
      Источник новости
    </NuxtLink>
  </article>
</template>

<style scoped>
.news-article { max-width: 760px; margin-inline: auto; padding-block: 20px; overflow-wrap: anywhere; }
.news-article h1 { margin-block: 16px 8px; }
.article-meta { display: flex; flex-wrap: wrap; gap: 8px 16px; margin-bottom: 16px; color: #505d6b; }
.news-article :deep(img) { max-width: 100%; max-height: 480px; object-fit: contain; }
.news-article :deep(.rich-text-content) { margin-block: 16px; }
.news-article :deep(.rich-text-content p + p) { margin-top: 12px; }
.news-article > a { text-decoration: underline; }
</style>
