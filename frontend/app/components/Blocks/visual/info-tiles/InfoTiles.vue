<script setup>
import { computed, ref } from 'vue'
import { tileColor, tileGrid, tileItems, tileCategories, filterTiles, safeTileUrl as safeUrl } from '../../../../shared/blocks/infoTiles.js'
const props = defineProps({ settings: { type: Object, default: () => ({}) } })
const search = ref(''), category = ref('')
const allTiles = computed(() => tileItems(props.settings))
const categories = computed(() => tileCategories(allTiles.value))
const tiles = computed(() => filterTiles(allTiles.value, props.settings.searchable ? search.value : '',
  props.settings.filterable && categories.value.includes(category.value) ? category.value : ''))
const grid = computed(() => tileGrid(props.settings))
const icons = { calendar: '▦', document: '▤', heart: '♥', phone: '☎', location: '⌖', information: 'ⓘ', people: '♙', arrow: '➜' }
function linkFor(tile) {
  const type = tile.actionType || 'none'
  if (!['internal', 'external', 'file', 'media'].includes(type)) return ''
  return safeUrl(tile.actionUrl, type === 'internal')
}
function actionLabel(tile) {
  return ({ internal: 'Перейти', external: 'Открыть сайт', file: 'Открыть документ', media: 'Открыть медиа' })[tile.actionType] || 'Подробнее'
}
function tileStyle(tile) {
  return {
    '--tile-bg': tileColor(tile, 'backgroundColor'),
    '--tile-fg': tileColor(tile, 'textColor'),
    '--tile-accent': tileColor(tile, 'accentColor'),
  }
}
function visualType(tile) { return ['none', 'icon', 'image'].includes(tile.visualType) ? tile.visualType : 'none' }
</script>

<template>
  <section class="info-tiles" :class="'size-' + grid.size">
    <h2 v-if="settings.title">{{ settings.title }}</h2>
    <p v-if="settings.description" class="section-description">{{ settings.description }}</p>
    <div class="catalog-controls">
      <label v-if="settings.searchable">Поиск по названию и описанию <input v-model="search" type="search" /></label>
      <label v-if="settings.filterable && categories.length">Категория
        <select v-model="category"><option value="">Все категории</option><option v-for="name in categories" :key="name" :value="name">{{ name }}</option></select>
      </label>
    </div>
    <div class="tile-grid" :style="{ '--tile-columns': grid.columns }">
      <article v-for="(tile, index) in tiles" :key="tile.id || index" class="tile" :style="tileStyle(tile)">
        <img v-if="visualType(tile) === 'image' && safeUrl(tile.imageUrl)" class="tile-image" :src="safeUrl(tile.imageUrl)" :alt="tile.imageAlt || ''" loading="lazy" />
        <div v-else-if="visualType(tile) === 'icon' && icons[tile.icon]" class="tile-icon" aria-hidden="true">{{ icons[tile.icon] }}</div>
        <h3>{{ tile.title }}</h3>
        <p v-if="tile.category">{{ tile.category }}</p>
        <p v-if="tile.description">{{ tile.description }}</p>
        <a v-if="linkFor(tile)" class="tile-action" :href="linkFor(tile)" :aria-label="`${actionLabel(tile)}: ${tile.title}`" :target="tile.actionType === 'internal' ? undefined : '_blank'" :rel="tile.actionType === 'internal' ? undefined : 'noopener noreferrer'">
          {{ actionLabel(tile) }} <span aria-hidden="true">↗</span>
        </a>
      </article>
    </div>
    <p v-if="!tiles.length" class="empty" role="status">{{ allTiles.length ? 'Ничего не найдено. Измените запрос или категорию.' : 'Карточки пока не добавлены.' }}</p>
  </section>
</template>

<style scoped>
.info-tiles h2 { margin: 0 0 24px; }
.catalog-controls { display:flex; flex-wrap:wrap; gap:16px; margin-bottom:16px; }
.catalog-controls label { display:grid; gap:6px; max-width:100%; }
.catalog-controls input, .catalog-controls select { max-width:100%; padding:10px; border:1px solid #94a3b8; border-radius:6px; font:inherit; }
.section-description { margin: 0 0 18px; overflow-wrap: anywhere; }
.tile-grid { display: grid; grid-template-columns: repeat(var(--tile-columns), minmax(0, 1fr)); gap: 18px; }
.tile { --block-text-color: var(--tile-fg); min-width: 0; border: 1px solid #dbe5ec; border-radius: 12px; padding: 24px; background: var(--tile-bg); color: var(--tile-fg); overflow-wrap: anywhere; }
.tile h3 { margin: 0 0 10px; font-size: 20px; color: inherit; }
.tile p { margin: 0; line-height: 1.5; color: inherit; }
.tile-image { width: 100%; aspect-ratio: 16 / 9; object-fit: cover; display: block; border-radius: 8px; margin-bottom: 16px; }
.tile-icon { font-size: 36px; line-height: 1; color: var(--tile-accent); margin-bottom: 16px; }
.tile-action { display: inline-flex; gap: 6px; margin-top: 16px; color: var(--tile-accent); font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }
.tile-action:hover, .tile-action:focus-visible { text-decoration-thickness: 2px; }
.size-compact .tile { padding: 14px; }
.size-compact .tile h3 { font-size: 18px; }
.size-large .tile { padding: 34px; }
.size-large .tile h3 { font-size: 24px; }
.empty { color: #667; }
@media (max-width: 900px) { .tile-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 560px) { .tile-grid { grid-template-columns: 1fr; } }
</style>
