<script setup>
import { computed, ref } from 'vue'
import { tileColor, tileGrid, tileItems, tileCategories, filterTiles, groupedTileList, safeTileUrl as safeUrl } from '../../../../shared/blocks/infoTiles.js'
const props = defineProps({ settings: { type: Object, default: () => ({}) } })
const search = ref(''), category = ref('')
const allTiles = computed(() => tileItems(props.settings))
const categories = computed(() => tileCategories(allTiles.value))
const tiles = computed(() => filterTiles(allTiles.value, props.settings.searchable ? search.value : '',
  props.settings.filterable && categories.value.includes(category.value) ? category.value : ''))
const listMode = computed(() => props.settings.displayMode === 'list')
const groups = computed(() => groupedTileList(allTiles.value, props.settings.searchable ? search.value : '',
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
      <label v-if="settings.searchable">{{ listMode ? "Поиск по списку" : "Поиск по названию и описанию" }} <input v-model="search" type="search" /></label>
      <label v-if="settings.filterable && categories.length">{{ listMode ? "Группа" : "Категория" }}
        <select v-model="category"><option value="">{{ listMode ? "Все группы" : "Все категории" }}</option><option v-for="name in categories" :key="name" :value="name">{{ name }}</option></select>
      </label>
    </div>
    <template v-if="listMode">
      <div v-for="group in groups" :key="group.name" class="list-group">
        <h3 v-if="group.name || groups.length > 1">{{ group.name || 'Без группы' }}</h3>
        <ul class="group-items">
          <li v-for="(tile, index) in group.items" :key="tile.id || index">
            <a v-if="linkFor(tile)" :href="linkFor(tile)"
              :target="tile.actionType === 'internal' ? undefined : '_blank'"
              :rel="tile.actionType === 'internal' ? undefined : 'noopener noreferrer'">{{ tile.title }}</a>
            <strong v-else>{{ tile.title }}</strong>
            <p v-if="tile.description">{{ tile.description }}</p>
          </li>
        </ul>
      </div>
      <p v-if="!groups.length" class="empty" role="status">{{ allTiles.length ? 'Ничего не найдено. Измените запрос или группу.' : 'Информация готовится к публикации.' }}</p>
      <button v-if="(settings.searchable && search) || (settings.filterable && category)" type="button" class="reset-list" @click="search = ''; category = ''">Сбросить поиск и фильтр</button>
    </template>
    <div v-else class="tile-grid" :style="{ '--tile-columns': grid.columns }">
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
    <p v-if="!listMode && !tiles.length" class="empty" role="status">{{ allTiles.length ? 'Ничего не найдено. Измените запрос или категорию.' : 'Карточки пока не добавлены.' }}</p>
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
.list-group { margin: 0 0 24px; }
.list-group h3 { font-size: 20px; font-weight: 650; margin: 0 0 8px; overflow-wrap: anywhere; }
.group-items { list-style: none; padding: 0; margin: 0; border-top: 1px solid var(--brand-gray, #dbe5ec); }
.group-items li { padding: 12px 0; border-bottom: 1px solid var(--brand-gray, #dbe5ec); overflow-wrap: anywhere; }
.group-items a { color: var(--brand-orange-dark, #a74400); text-decoration: underline; text-underline-offset: 3px; font-weight: 600; }
.group-items p { margin: 5px 0 0; line-height: 1.55; white-space: pre-line; }
.reset-list { text-decoration: underline; cursor: pointer; color: var(--brand-orange-dark, #a74400); }
.info-tiles :is(a, button, input, select):focus-visible { outline: 2px solid var(--brand-orange-dark, #a74400); outline-offset: 3px; }
.empty { color: #667; }
@media (max-width: 900px) { .tile-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 560px) { .tile-grid { grid-template-columns: 1fr; } }
</style>
