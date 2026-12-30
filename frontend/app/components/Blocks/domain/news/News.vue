<script setup>
import NewsMeta from './NewsMeta.vue'
import { computed, ref, useId, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { NuxtLink } from '#components'
import SafeImage from '../../../ui/SafeImage.vue'
import RichTextContent from '../../../ui/RichTextContent.vue'
import { defaultNewsItems, newsArchiveUrl, localNewsArchive, newsLink, newsPublication } from '~/shared/news.js'

const props = defineProps({ settings: { type: Object, default: () => ({}) }, archive: Boolean, draftPreview: Boolean })
const emit = defineEmits(['open-article'])
const isArchive = computed(() => props.archive || props.settings.newsMode === 'archive')

const newsItems = computed(() => (Array.isArray(props.settings.items) ? props.settings.items : defaultNewsItems)
  .filter(item => item && typeof item === 'object')
  .map(item => ({ ...item, href: newsLink(item.articleUrl || item.linkUrl), ...newsPublication(item) })))
const pinned = computed(() => newsItems.value.find(item => item.pinned === true))
const ordered = computed(() => [...newsItems.value].sort((a, b) =>
  Number(b === pinned.value) - Number(a === pinned.value) ||
  b.publicationOrder.localeCompare(a.publicationOrder),
))
const featured = computed(() => isArchive.value ? ordered.value : ordered.value.slice(0, 3))
const additional = computed(() => isArchive.value ? [] : ordered.value.slice(3))
const groups = computed(() => [
  { id: 'latest', items: featured.value },
  { id: 'previous', items: additional.value },
].filter(group => group.items.length))
const archiveUrl = computed(() => {
  const url = newsLink(props.settings.archiveUrl)
  return !url || /^https?:\/\/(?:www\.)?aokb28\.su\/news\/?$/i.test(url) || url === newsArchiveUrl
    ? localNewsArchive
    : url
})

const carousel = ref(null)
const carouselId = useId()
const canPrevious = ref(false)
const canNext = ref(false)
let resizeObserver

function updateCarousel() {
  const track = carousel.value
  canPrevious.value = !!track && track.scrollLeft > 1
  canNext.value = !!track && track.scrollLeft + track.clientWidth < track.scrollWidth - 1
}

function setCarousel(element) {
  if (carousel.value === element) return
  if (carousel.value) resizeObserver?.unobserve(carousel.value)
  carousel.value = element
  if (element) resizeObserver?.observe(element)
  nextTick(updateCarousel)
}

function moveCarousel(direction) {
  const track = carousel.value
  if (!track) return
  const card = track.firstElementChild
  const step = card ? card.getBoundingClientRect().width + parseFloat(getComputedStyle(track).columnGap || 0) : track.clientWidth
  track.scrollBy({
    left: direction * step,
    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
  })
}

onMounted(() => {
  resizeObserver = new ResizeObserver(updateCarousel)
  if (carousel.value) resizeObserver.observe(carousel.value)
  updateCarousel()
})
watch(additional, () => nextTick(updateCarousel))
onBeforeUnmount(() => resizeObserver?.disconnect())
</script>

<template>
  <section class="news-block">
    <header class="news-header">
      <h1 v-if="isArchive">{{ settings.title || 'Все новости' }}</h1>
      <h2 v-else>{{ settings.title || 'Новости и объявления' }}</h2>
      <NuxtLink v-if="!isArchive" :to="archiveUrl" class="archive-link">
        Все новости
        <UIcon name="i-tabler-arrow-right" :size="20" aria-hidden="true" />
      </NuxtLink>
    </header>
    <RichTextContent v-if="settings.descriptionHtml || settings.description" class="section-description" :html="settings.descriptionHtml" :plain="settings.description" />

    <section v-for="group in groups" :key="group.id" class="news-group"
      :aria-label="group.id === 'previous' ? 'Предыдущие новости' : 'Последние новости'">
      <header v-if="group.id === 'previous'" class="carousel-header">
        <h3>Может быть интересно</h3>
        <div v-show="canPrevious || canNext" class="carousel-controls">
          <button type="button" :aria-controls="carouselId" aria-label="Предыдущие карточки"
            :disabled="!canPrevious" @click="moveCarousel(-1)">
            <UIcon name="i-tabler-arrow-left" :size="20" aria-hidden="true" />
          </button>
          <button type="button" :aria-controls="carouselId" aria-label="Следующие карточки"
            :disabled="!canNext" @click="moveCarousel(1)">
            <UIcon name="i-tabler-arrow-right" :size="20" aria-hidden="true" />
          </button>
        </div>
      </header>
      <div
        :id="group.id === 'previous' ? carouselId : undefined"
        :ref="group.id === 'previous' ? setCarousel : undefined"
        :class="group.id === 'previous' ? 'news-carousel' : 'card-grid'"
        :tabindex="group.id === 'previous' ? 0 : undefined"
        @scroll.passive="group.id === 'previous' && updateCarousel()"
        @keydown.left.self.prevent="group.id === 'previous' && moveCarousel(-1)"
        @keydown.right.self.prevent="group.id === 'previous' && moveCarousel(1)"
      >
      <article
        v-for="(item, index) in group.items"
        :key="item.id ?? index"
        :id="isArchive && item.articleUrl ? 'news-' + item.articleUrl.split('/').filter(Boolean).pop() : undefined"
        class="news-card"
        :class="{ 'news-card-pinned': item === pinned, 'featured-news': !isArchive && group.id === 'latest' }"
      >
        <div class="card-copy">
          <div v-if="group.id === 'previous' && (item.dateLabel || item.category)" class="card-meta">
            <time v-if="item.dateLabel" :datetime="item.datetime">{{ item.dateLabel }}</time>
            <span v-if="item.category" class="card-category">{{ item.category }}</span>
          </div>
          <NewsMeta v-else-if="group.id === 'latest'" :category="item.category" :date-label="item.dateLabel" :datetime="item.datetime" />
          <component :is="isArchive ? 'h2' : 'h3'">{{ item.title || 'Новость' }}</component>
          <RichTextContent v-if="group.id === 'latest' && (item.descriptionHtml || item.description)" class="card-description" data-typography="compact" :html="item.descriptionHtml" :plain="item.description" />
        </div>
        <div v-if="item.image || !isArchive" class="card-media" :class="{ 'card-media-cover': !isArchive || item.imageFit === 'cover' }">
          <SafeImage v-if="item.image" :src="item.image" alt="" />
          <UIcon v-else name="i-tabler-news" :size="36" aria-hidden="true" />
        </div>
        <button v-if="draftPreview" type="button" class="card-link"
          :aria-label="`Подробнее: ${item.title || 'Новость'}`" @click="emit('open-article', item)">
          Подробнее
          <UIcon name="i-tabler-arrow-right" :size="18" aria-hidden="true" />
        </button>
        <NuxtLink v-else-if="item.href" :to="item.href" class="card-link" :aria-label="`Подробнее: ${item.title || 'Новость'}`">
          Подробнее
          <UIcon name="i-tabler-arrow-right" :size="18" aria-hidden="true" />
        </NuxtLink>
      </article>
      </div>
    </section>
    <p v-if="!featured.length">{{ isArchive ? 'Новостей пока нет.' : 'Добавьте новости в настройках блока.' }}</p>
  </section>
</template>

<style scoped>
.news-block {
  container: news / inline-size;
  --news-ink: var(--brand-graphite, #313b48);
  --news-border: var(--brand-gray, #dbe0e8);
  --news-accent: var(--brand-orange, #ff6f15);
  --news-muted: #505d6b;
  color: var(--news-ink);
}

.news-header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; }
.news-header :is(h1, h2) { margin: 0; font-size: clamp(26px, 4cqi, 42px); font-weight: 700; line-height: 1.15; }
.section-description { max-width: 68ch; margin-block: 12px 22px; }
.card-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-block: 20px; }
.news-card {
  display: flex;
  flex-direction: column;
  min-width: 0;
  border: 1px solid var(--news-border);
  border-block-start: 4px solid var(--news-border);
  border-radius: 14px;
  background: #fff;
}
.news-card-pinned { border-block-start-color: var(--news-accent); }
.news-card:focus-within { box-shadow: 0 4px 16px #313b4814; }
.card-copy { flex: 1; padding: 16px 18px; }
.card-copy :is(h2, h3) { margin: 0 0 8px; font-size: clamp(18px, 2.1cqi, 25px); font-weight: 700; line-height: 1.25; overflow-wrap: anywhere; }
.card-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; margin-block-end: 10px; }
time { color: var(--news-muted); font-size: 13px; }
.card-category { padding: 3px 8px; border-radius: 5px; background: #fff0e5; font-size: 12px; font-weight: 700; overflow-wrap: anywhere; }
.featured-news .card-media {
  order: -1;
  margin: 0;
  border-radius: 10px 10px 0 0;
}
.card-description { color: var(--news-muted); }
.card-media {
  position: relative;
  display: grid;
  place-items: center;
  aspect-ratio: 16 / 9;
  overflow: hidden;
  margin: 0 18px 18px; border-radius: 10px;
  background: #f4f5f7;
  color: var(--news-muted);
}
.card-media :deep(.safe-media) { position: absolute; inset: 0; }
.card-media :deep(.safe-media), .card-media :deep(.media-fallback) { width: 100%; height: 100%; min-height: 0; }
.card-media :deep(.safe-media > img) {
  display: block;
  width: 100%;
  height: 100%;
  max-height: none;
  object-fit: contain;
  object-position: center;
  border-radius: 0;
}
.card-media-cover :deep(.safe-media > img) { object-fit: cover; }
.card-link {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 8px 18px;
  border-block-start: 1px solid var(--news-border);
  border-radius: 0 0 13px 13px;
  color: inherit;
  font-size: 14px;
  font-weight: 700;
  text-decoration: none;
}
button.card-link { border: 0; border-block-start: 1px solid var(--news-border); background: transparent; cursor: pointer; }
.news-card { scroll-margin-top: 24px; position: relative; isolation: isolate; }
.card-link::after { content: ""; position: absolute; inset: 0; z-index: 1; border-radius: 14px; cursor: pointer; }
.card-description :deep(a) { position: relative; z-index: 2; }
.news-card:has(.card-link):is(:hover, :focus-within) { border-color: var(--news-accent); }
.news-card:has(.card-link:focus-visible) { outline: 3px solid var(--news-ink); }
.news-card:hover .card-link, .card-link:focus-visible { background: #fff0e5; text-decoration: underline; }
.carousel-header { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-block: 24px 12px; }
.carousel-header h3 { margin: 0; font-size: 22px; }
.carousel-controls { display: flex; flex: none; gap: 8px; }
.carousel-controls button {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border: 1px solid var(--news-border);
  border-radius: 8px;
  color: #fff;
  background: var(--news-ink);
  cursor: pointer;
}
.carousel-controls button:disabled { opacity: .4; cursor: default; }
.carousel-controls button:hover:not(:disabled) { background: #252d37; border-color: var(--news-accent); }
.news-carousel {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: calc((100% - 16px) / 2);
  gap: 16px;
  overflow-x: auto;
  overscroll-behavior-x: contain;
  scroll-snap-type: x mandatory;
  padding: 4px 4px 12px;
  scroll-padding-inline: 4px;
}
.news-carousel > .news-card {
  scroll-snap-align: start;
  display: grid;
  grid-template-columns: 30% minmax(0, 1fr);
  grid-template-rows: 1fr auto;
  border-block-start-width: 1px;
}
.news-carousel .card-media { grid-area: 1 / 1 / 3 / 2; margin: 0; aspect-ratio: auto; border-radius: 13px 0 0 13px; }
.news-carousel .card-copy { padding: 14px 16px 4px; }
.news-carousel .card-copy :is(h2, h3) { font-size: 18px; }
.news-carousel .card-meta { gap: 4px 8px; margin-block-end: 8px; }
.news-carousel .card-link { padding-inline: 16px; font-size: 14px; border-top: 0; }
.carousel-header h3 { font-weight: 700; }
.archive-link { display: inline-flex; align-items: center; gap: 10px; min-height: 44px; padding: 9px 14px; }
.archive-link { display: flex; align-items: center; gap: 10px; min-height: 44px; padding: 9px 14px; }
.news-more summary { cursor: pointer; list-style: none; font-weight: 700; flex-wrap: wrap; }
.news-more summary strong { margin-inline-end: auto; }
.news-more summary::-webkit-details-marker { display: none; }
.news-more[open] summary svg { transform: rotate(180deg); }
.news-more[open] .when-closed, .news-more:not([open]) .when-open { display: none; }
.news-more ul { margin: 0; padding: 0; list-style: none; }
.news-more li { border-top: 1px solid var(--news-border); }
.list-link { justify-content: space-between; color: inherit; text-decoration: none; }
.news-more li:last-child .list-link { border-radius: 0 0 13px 13px; }
.list-copy { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 14px; }
.list-copy time { flex: 0 0 10em; }
.list-icon { flex: none; }
.archive-link { display: inline-flex; border-radius: 8px; color: #fff; background: var(--news-ink); font-weight: 700; text-decoration: none; }
.archive-link:hover { text-decoration: underline; }
.news-block :is(button, a, .news-carousel):focus-visible { outline: 3px solid var(--news-ink); outline-offset: 2px; }

@container news (max-width: 800px) {
  .card-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .news-carousel { grid-auto-columns: 85%; }
}

@container news (max-width: 520px) {
  .card-grid { grid-template-columns: minmax(0, 1fr); }
  .news-carousel { grid-auto-columns: 100%; }
  .news-carousel > .news-card { display: flex; }
  .news-carousel .card-media { order: -1; aspect-ratio: 2 / 1; border-radius: 13px 13px 0 0; }
  .carousel-header { gap: 8px; }
  .carousel-header h3 { min-width: 0; font-size: 18px; overflow-wrap: anywhere; }
  .news-header { row-gap: 8px; }
}
</style>
