<script setup>
import { computed, ref, inject } from 'vue'
import { getPagePresets } from '../../shared/pagePresets.js'
import { getBlockInsertionHint } from '../../shared/editorHints.js'
import { getInsertableBlocks } from '../../shared/blocks/palette.js'
import { BLOCK_CATEGORIES, blockCategory, blockIcon, matchesBlockSearch } from '../../shared/editorDesign.js'
import EditorHint from '../ui/EditorHint.vue'
const emit = defineEmits(['add-block','add-preset'])
const presets=getPagePresets()
const search = ref('')
const openCategories = ref(['Текст и оформление'])
const catalogEditor = inject('catalogEditor',null)
const inCatalog = computed(() => Boolean(catalogEditor?.context.value.catalog))
const paletteParentRecord = computed(() => {
  if (!inCatalog.value) return null
  return catalogEditor.context.value.path.find(row => row.id === catalogEditor.paletteParent.value) ?? null
})
const itemsOnly = computed(() => paletteParentRecord.value?.type === 'catalogEntry' && catalogEditor.view.value?.tab === 'items')
const insertionHint = computed(() => getBlockInsertionHint({
  inCatalog:inCatalog.value,
  parentType:paletteParentRecord.value?.type,
  itemsOnly:itemsOnly.value,
  parentTitle:paletteParentRecord.value?.settings?.title || paletteParentRecord.value?.name,
}))
const availableBlocks = computed(() => {
  if (!inCatalog.value) return getInsertableBlocks()
  return getInsertableBlocks(true).filter(block => catalogEditor.allowed(catalogEditor.paletteParent.value)?.includes(block.type)
    && (paletteParentRecord.value?.type !== 'catalogEntry' || (itemsOnly.value ? block.type === 'catalogDetail' : block.type !== 'catalogDetail')))
})
const filteredGroups = computed(() => BLOCK_CATEGORIES.map(title => ({
  title,
  blocks: availableBlocks.value.filter(block => blockCategory(block.type) === title && matchesBlockSearch(block, search.value)),
})).filter(group => group.blocks.length))
const filteredCount = computed(() => filteredGroups.value.reduce((total, group) => total + group.blocks.length, 0))
function isGroupOpen(title) {
  return Boolean(search.value.trim()) || openCategories.value.includes(title)
}
function toggleGroup(title, event) {
  const next = new Set(openCategories.value)
  if (event.currentTarget.open) next.add(title)
  else next.delete(title)
  openCategories.value = [...next]
}
</script>

<template>
  <section class="palette">
    <div class="palette-tools">
      <details v-if="!inCatalog">
        <summary>Готовые наборы для разделов</summary>
        <p class="palette-empty">Набор добавляется в конец выбранной страницы. Проверьте наполнение и источники, заполните оставшиеся подсказки перед публикацией.</p>
        <template v-for="preset in presets" :key="preset.id">
          <button type="button" class="editor-button palette-item" :title="preset.description" @click="emit('add-preset',preset.id)">{{ preset.title }}</button>
          <button v-if="preset.id === 'centers'" type="button" class="editor-button palette-item" title="Заголовок и пустой каталог. Выберите реальные записи справочника после добавления набора." @click="emit('add-preset','centersDirectory')">Центры — из справочника</button>
        </template>
      </details>
      <div class="palette-heading">
        <h2>Библиотека блоков</h2>
        <span class="palette-count">{{ filteredCount }}</span>
      </div>
      <label class="palette-search-label" for="palette-search">Поиск блока</label>
      <input id="palette-search" v-model="search" class="palette-search" type="search" placeholder="Название или описание…" autocomplete="off" />
      <EditorHint>{{ insertionHint }}</EditorHint>
    </div>
    <div class="palette-groups">
      <details v-for="group in filteredGroups" :key="group.title" class="palette-group" :open="isGroupOpen(group.title)" @toggle="toggleGroup(group.title, $event)">
        <summary><span>{{ group.title }}</span><span class="palette-group-count">{{ group.blocks.length }}</span></summary>
        <div class="palette-list">
          <button v-for="block in group.blocks" :key="block.type"
            draggable="true" @dragstart="$event.dataTransfer.setData('application/x-aokb-type', block.type)"
            class="editor-button editor-button--quiet palette-item" type="button" :title="block.description"
            @click="emit('add-block', block)">
            <span class="palette-icon"><UIcon :name="blockIcon(block.type)" :size="15" mode="svg" aria-hidden="true" /></span>
            <span class="palette-name">
              <span class="palette-title">{{ block.title }}</span>
              <span class="palette-description">{{ block.description }}</span>
            </span>
          </button>
        </div>
      </details>
      <p v-if="filteredGroups.length === 0" class="palette-empty">Ничего не найдено</p>
    </div>
  </section>
</template>

<style scoped>
.palette { display: grid; gap: var(--editor-space-2); min-width: 0; }
.palette-tools { position:sticky; top:0; z-index:1; display:grid; gap:var(--editor-space-2); padding:2px 0 6px; background:var(--editor-surface); }
.palette-tools summary { cursor:pointer; }
.palette-heading { display: flex; justify-content: space-between; align-items: center; gap: var(--editor-space-1); }
.palette-heading h2 { margin: 0; font-size: 15px; color: var(--editor-ink); }
.palette-count, .palette-search-label, .palette-empty { color: var(--editor-ink-soft); font-size: 12px; }
.palette-search-label { display: grid; gap: var(--editor-space-1); }
.palette-search { box-sizing: border-box; width: 100%; min-width: 0; min-height: var(--editor-control-height); padding: 6px 8px; border: 1px solid var(--editor-border); border-radius: var(--editor-radius-sm); background: var(--editor-surface); color: var(--editor-ink); font-size: 12px; }
.palette-groups { display:grid; gap:var(--editor-space-2); }
.palette-group { min-width:0; }
.palette-group > summary { display:flex; align-items:center; justify-content:space-between; gap:var(--editor-space-2); padding:6px 4px; color:var(--editor-ink); font-size:12px; font-weight:600; cursor:pointer; }
.palette-group-count { flex:0 0 auto; color:var(--editor-ink-soft); font-size:11px; font-weight:400; }
.palette-list { display: grid; gap: 2px; }
.editor-button.palette-item { min-width: 0; width: 100%; justify-content: flex-start; gap: var(--editor-space-2); text-align: left; }
.palette-icon { display: grid; place-items: center; flex: 0 0 22px; height: 22px; border-radius: var(--editor-radius-sm); background: var(--editor-canvas); color: var(--editor-ink); }
.palette-name { display: grid; gap: 2px; min-width: 0; overflow-wrap: anywhere; }
.palette-title { font-size: 12px; font-weight: 600; }
.palette-description { color: var(--editor-ink-soft); font-size: 11px; font-weight: 400; line-height: 1.4; }
</style>
