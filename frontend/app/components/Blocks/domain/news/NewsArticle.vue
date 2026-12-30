<script setup>
import NewsMeta from './NewsMeta.vue'
import RichTextContent from '~/components/ui/RichTextContent.vue'
import SafeImage from '~/components/ui/SafeImage.vue'
import { newsLink, newsPublication } from '~/shared/news.js'
import { EMPTY_RICH_TEXT } from '~/utils/sanitize'

const { item } = defineProps({ item: { type: Object, required: true } })

const publication = computed(() => newsPublication(item))
const body = computed(() => item.bodyHtml?.trim() === EMPTY_RICH_TEXT ? undefined : item.bodyHtml?.trim())
const source = computed(() => newsLink(item.linkUrl))
</script>

<template>
  <article class="news-article container">
    <slot name="back" />
    <NewsMeta :category="item.category" :date-label="publication.dateLabel" :datetime="publication.datetime" />
    <h1>{{ item.title || 'Новость' }}</h1>
    <div class="article-copy">
      <RichTextContent
        :html="body || item.descriptionHtml"
        :plain="body ? undefined : item.description"
      />
    </div>
    <SafeImage v-if="item.image" class="article-cover" :src="item.image" alt="" />
    <NuxtLink v-if="source && source.replace(/\/$/, '') !== item.articleUrl?.replace(/\/$/, '')" class="article-source" :to="source">
      Источник новости
    </NuxtLink>
  </article>
</template>

<style scoped>
.news-article.container {
  max-width: 800px;
  margin-inline: auto;
  padding-block: 20px 36px;
  overflow-wrap: anywhere;
}
.news-article h1 {
  margin: 0 0 clamp(18px, 2vw, 28px);
  text-align: left;
  font-size: clamp(1.75rem, 3.2vw, 2.75rem);
  font-weight: 700;
  line-height: 1.16;
  text-wrap: balance;
}
.article-copy { font-size: clamp(1rem, 1.2vw, 1.125rem); line-height: 1.7; }
.article-cover { margin-top: 24px; }
.article-cover :deep(img) { display: block; margin-inline: auto; width: auto; height: auto; max-width: 100%; }
.article-source { display: inline-block; margin-top: 20px; text-decoration: underline; }
</style>
