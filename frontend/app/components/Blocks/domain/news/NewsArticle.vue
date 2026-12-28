<script setup>
import RichTextContent from '~/components/ui/RichTextContent.vue'
import SafeImage from '~/components/ui/SafeImage.vue'
import { localNewsArchive, newsLink, newsPublication } from '~/shared/news.js'
import { EMPTY_RICH_TEXT } from '~/utils/sanitize'

const { item } = defineProps({ item: { type: Object, required: true } })

const publication = computed(() => newsPublication(item))
const body = computed(() => item.bodyHtml?.trim() === EMPTY_RICH_TEXT ? undefined : item.bodyHtml?.trim())
const archiveTarget = computed(() => {
  const slug = item.articleUrl?.match(/^\/news\/([a-z0-9_-]+)\/?$/i)?.[1]
  return slug ? localNewsArchive + '#news-' + slug : localNewsArchive
})
const source = computed(() => newsLink(item.linkUrl))
</script>

<template>
  <article class="news-article container">
    <h1>{{ item.title || 'Новость' }}</h1>
    <slot name="back"><NuxtLink :to="archiveTarget" class="article-back"><UIcon name="i-tabler-arrow-left" aria-hidden="true" /> Все новости</NuxtLink></slot>
    <div v-if="publication.dateLabel || item.category" class="article-meta">
      <time v-if="publication.dateLabel" :datetime="publication.datetime">{{ publication.dateLabel }}</time>
      <span v-if="item.category">{{ item.category }}</span>
    </div>
    <div class="article-layout">
      <SafeImage v-if="item.image" class="article-cover" eager :src="item.image" alt="" />
      <div class="article-copy">
        <RichTextContent
          :html="body || item.descriptionHtml"
          :plain="body ? undefined : item.description"
        />
        <NuxtLink v-if="source && source.replace(/\/$/, '') !== item.articleUrl?.replace(/\/$/, '')" :to="source">
          Источник новости
        </NuxtLink>
      </div>
    </div>
  </article>
</template>

<style scoped>
.news-article { container: article / inline-size; padding-block: 20px; overflow-wrap: anywhere; }
.news-article h1 { margin: 0 0 8px; text-align: left; font-size: clamp(26px, 3vw, 32px); font-weight: 700; line-height: 1.2; text-wrap: balance; }
.article-back { display: inline-flex; min-height: 44px; align-items: center; gap: 8px; font-weight: 600; }
.article-meta { font-size: 15px; align-items: center; display: flex; flex-wrap: wrap; gap: 8px 16px; margin-bottom: 16px; color: #505d6b; }
.article-layout { display: grid; grid-template-columns: minmax(0, 1fr); align-items: start; gap: 20px; }
.article-cover { width: 100%; aspect-ratio: 16 / 10; }
.article-copy { min-width: 0; max-width: 76ch; line-height: 1.65; }
@container article (min-width: 700px) {
  .article-layout:has(.article-cover) {
    grid-template-columns: 42% minmax(0, 1fr);
    gap: clamp(24px, 3cqi, 44px);
  }
}
.article-cover :deep(img), .article-cover :deep(.media-fallback) { display: block; width: 100%; height: 100%; }
.news-article :deep(img) { max-width: 100%; max-height: 480px; object-fit: contain; }
.news-article :deep(.rich-text-content) { margin: 0; }
.news-article :deep(.rich-text-content p + p) { margin-top: 12px; }
.article-copy :deep(.rich-text-content > :first-child) { margin-top: 0; }
.article-copy > a { display: inline-block; margin-top: 16px; }
.article-back, .article-copy > a { text-decoration: underline; }
.article-meta span { background: #fff0e5; border-radius: 4px; padding: 4px 8px; font-weight: 600; }
</style>
