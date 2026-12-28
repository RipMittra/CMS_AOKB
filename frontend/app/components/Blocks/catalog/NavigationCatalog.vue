<script setup>
import { catalogKeys, compactQuery, publicId } from '~/shared/publicUrls.js'
import { computed, ref, watch, nextTick, provide } from 'vue'
import { catalogEntries, catalogDetails, catalogContent, resolveCatalogSelection, catalogQueryKeys } from '../../../shared/blocks/navigationCatalog.js'
import { findBlock } from '../../../shared/blocks/tree.js'
const props = defineProps({ block:{type:Object,required:true}, selectedId:String, editorMode:Boolean, editorView:Object })
const route = useRoute()
const router = useRouter()
const keys = computed(() => catalogKeys(props.block.id))
const legacy = computed(() => catalogQueryKeys(props.block.id))
function selected(kind, rows) {
  const value = route.query[keys.value[kind]]
  if (value === undefined) return route.query[legacy.value[kind]]
  return rows.find(row => publicId(row.id) === value)?.id
}
const local = ref(null)
const search = ref('')
const heading = ref(null)
const detailHeading = ref(null)
const menu = ref(null)
// Only the two medical directories use this presentation.
const medicalDirectory = computed(() =>
  ['perinatal-import-2', 'transfer-e9b6de478b4a843666d4'].includes(props.block.id))
const showDirectory = ref(false)
const readingUnit = computed(() => medicalDirectory.value && !props.editorMode &&
  (selection.value.detail || selected('entry', entries.value)) && !showDirectory.value)
provide('medicalDirectory', medicalDirectory)
const detailSearch = ref('')
const entries = computed(() => catalogEntries(props.block))
const normalizeSearch = value => String(value ?? '').toLocaleLowerCase('ru').replaceAll('ё','е').trim()
const filtered = computed(() => entries.value.filter(row => normalizeSearch([row.settings?.title,row.name,...catalogDetails(row).map(child=>child.settings?.title)].join(' ')).includes(normalizeSearch(search.value))))
const selection = computed(() => {
  if (local.value) return resolveCatalogSelection(props.block,local.value)
  const entry = selected('entry',entries.value)
  const row = entries.value.find(item => item.id === entry) ?? entries.value[0]
  return resolveCatalogSelection(props.block,{
    entry, tab:route.query[keys.value.tab] ?? route.query[legacy.value.tab],
    detail:selected('detail',catalogDetails(row)),
  })
})
const entry = computed(() => selection.value.entry)
provide('catalogHeadingLevel', computed(() => selection.value.detail ? 4 : 3))
provide('catalogDepartmentTitle', computed(() => selection.value.detail?.settings?.title || ''))
const details = computed(() => catalogDetails(entry.value))
const filteredDetails = computed(() => details.value.filter(row => `${title(row)} ${row.settings?.unitSummary || ''}`.toLocaleLowerCase('ru').includes(detailSearch.value.trim().toLocaleLowerCase('ru'))))
const nestedMatches = row => normalizeSearch(search.value) ? catalogDetails(row).filter(child => normalizeSearch(child.settings?.title || child.name).includes(normalizeSearch(search.value))) : []
const descriptionLabel = computed(() => props.block.settings?.descriptionLabel || 'Описание')
const collectionLabel = computed(() => props.block.settings?.collectionLabel || 'Записи')
const title = row => row?.settings?.title || row?.name || 'Без названия'
watch(() => entry.value?.id, () => { detailSearch.value = '' })
async function returnToEntries() {
  showDirectory.value = true
  search.value = ''
  await nextTick()
  menu.value?.focus({preventScroll:true})
  if (!props.editorMode) menu.value?.scrollIntoView({block:'nearest',behavior:'auto'})
}
async function select(entryId, tab = 'description', detailId, focusContent = true) {
  showDirectory.value = false
  const next = {entry:entryId,tab,detail:detailId}
  if (props.editorMode) local.value = next
  else {
    const query = compactQuery(route.query)
    for (const key of Object.values(keys.value)) delete query[key]
    if (entryId) query[keys.value.entry] = publicId(entryId)
    if (tab === 'items') query[keys.value.tab] = tab
    if (detailId) query[keys.value.detail] = publicId(detailId)
    await router.push({query,hash:route.hash})
  }
  await nextTick()
  if (!props.editorMode && focusContent) {
    const target = detailHeading.value ?? heading.value
    target?.focus({preventScroll:true})
    target?.scrollIntoView({block:'nearest',behavior:'auto'})
  }
}
watch([() => props.selectedId, () => props.editorView], ([id,view]) => {
  if (!props.editorMode || !id) return
  if (view?.catalog === props.block.id && view.entry && entries.value.some(row => row.id === view.entry)) {
    local.value = {entry:view.entry,tab:view.tab,detail:view.detail}
    return
  }
  for (const row of entries.value) {
    if (!findBlock([row],id)) continue
    const detail = catalogDetails(row).find(child => findBlock([child],id))
    local.value = {entry:row.id,tab:detail ? 'items' : 'description',detail:detail?.id}
    break
  }
}, {immediate:true})
function switchTab(event) {
  if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return
  event.preventDefault()
  const tab = event.key === 'Home' ? 'description' : event.key === 'End' ? 'items' : selection.value.tab === 'items' ? 'description' : 'items'
  const tablist = event.currentTarget
  select(entry.value?.id,tab,undefined,false).then(() => tablist?.querySelector(`[data-tab="${tab}"]`)?.focus())
}
</script>

<template>
  <div class="navigation-catalog" :class="{
    'medical-directory': medicalDirectory,
    'reading-unit': readingUnit,
  }">
    <nav aria-label="Навигация каталога" class="catalog-crumbs">
      <button type="button" @click="returnToEntries">{{ block.settings?.title || 'Каталог' }}</button>
      <template v-if="entry"><span aria-hidden="true">/</span><button type="button" @click="select(entry.id)">{{ title(entry) }}</button></template>
      <template v-if="entry && selection.tab === 'items'"><span aria-hidden="true">/</span><button type="button" :aria-current="!selection.detail ? 'page' : undefined" @click="select(entry.id,'items')">{{ collectionLabel }}</button></template>
      <template v-if="selection.detail"><span aria-hidden="true">/</span><span aria-current="page">{{ title(selection.detail) }}</span></template>
    </nav>
    <div class="catalog-layout">
      <nav ref="menu" tabindex="-1" class="catalog-menu" :aria-label="block.settings?.title || 'Каталог'">
        <div class="catalog-menu-title">{{ block.settings?.title || 'Каталог' }} <span>{{ entries.length }}</span></div>
        <label v-if="block.settings?.searchable !== false" class="catalog-search">Поиск по названию<input v-model="search" type="search" placeholder="Введите название" /></label>
        <ul><li v-for="row in filtered" :key="row.id"><button type="button" :aria-current="entry?.id === row.id ? 'true' : undefined" @click="select(row.id)">{{ title(row) }}</button><ul v-if="nestedMatches(row).length"><li v-for="child in nestedMatches(row)" :key="child.id"><button type="button" @click="select(row.id,'items',child.id)">{{ title(child) }}</button></li></ul></li></ul>
        <p v-if="!filtered.length" role="status">{{ entries.length ? 'Ничего не найдено. Попробуйте другое название.' : 'Записей пока нет' }}</p>
        <button v-if="search" type="button" class="catalog-reset" @click="search = ''">Сбросить поиск</button>
      </nav>
      <div v-if="entry" class="catalog-main" :data-render-block="entry.id" :data-block-label="title(entry)">
        <button type="button" class="catalog-back catalog-mobile-back" @click="returnToEntries">← К списку: {{ block.settings?.title || 'Каталог' }}</button>
        <h2 ref="heading" tabindex="-1">{{ title(entry) }}</h2>
        <div v-if="details.length" class="catalog-tabs site-tabs" role="tablist" aria-label="Информация" @keydown="switchTab">
          <button v-for="tab in ['description','items']" :id="`${block.id}-${tab}`" :key="tab" type="button" role="tab" :data-tab="tab" :aria-label="tab === 'items' ? `${collectionLabel}: ${details.length}` : descriptionLabel" :aria-selected="selection.tab === tab" :tabindex="selection.tab === tab ? 0 : -1" :aria-controls="`${block.id}-panel`" @click="select(entry.id,tab,undefined,false)">{{ tab === 'description' ? descriptionLabel : collectionLabel }}<span v-if="tab === 'items'" class="catalog-count" aria-hidden="true">{{ details.length }}</span></button>
        </div>
        <div :id="`${block.id}-panel`" role="tabpanel" :aria-labelledby="`${block.id}-${selection.tab}`">
          <template v-if="selection.tab === 'description'">
            <p v-if="entry.settings?.unitSummary" class="catalog-summary">{{ entry.settings.unitSummary }}</p>
            <div class="catalog-body"><slot :blocks="catalogContent(entry)" /></div>

          </template>
          <div v-else-if="selection.detail" :data-render-block="selection.detail.id" :data-block-label="title(selection.detail)">
            <button type="button" class="catalog-back" @click="select(entry.id,'items')">← {{ collectionLabel }}: к списку</button>
            <h3 ref="detailHeading" tabindex="-1">{{ title(selection.detail) }}</h3>
            <p v-if="selection.detail.settings?.unitSummary" class="catalog-summary">{{ selection.detail.settings.unitSummary }}</p>
            <dl v-if="selection.detail.settings?.unitHours" class="catalog-facts"><div><dt>Режим работы</dt><dd>{{ selection.detail.settings.unitHours }}</dd></div></dl>
            <div class="catalog-body"><slot :blocks="catalogContent(selection.detail)" /></div>

          </div>
          <template v-else>
            <label v-if="details.length > 5" class="catalog-search catalog-detail-search">Найти в этом списке<input v-model="detailSearch" type="search" placeholder="Название или краткое описание" /></label>
            <ul class="catalog-details"><li v-for="detail in filteredDetails" :key="detail.id"><button type="button" @click="select(entry.id,'items',detail.id)"><span class="catalog-detail-title">{{ title(detail) }}<span aria-hidden="true"><UIcon name="i-tabler-arrow-right" mode="svg" :size="16" aria-hidden="true" /></span></span><span v-if="detail.settings?.unitSummary" class="catalog-detail-summary">{{ detail.settings.unitSummary }}</span><span v-if="detail.settings?.unitHours" class="catalog-detail-hours">Режим работы: {{ detail.settings.unitHours }}</span></button></li></ul>
            <p v-if="details.length && !filteredDetails.length" role="status">По вашему запросу ничего не найдено.</p>
            <button v-if="detailSearch" type="button" class="catalog-back" @click="detailSearch = ''">Показать весь список</button>
            <p v-if="!details.length">{{ collectionLabel }} пока не добавлены.</p>
          </template>
        </div>
      </div>
      <p v-else class="catalog-main">{{ editorMode ? 'Добавьте записи каталога в редакторе.' : 'Информация готовится к публикации.' }}</p>
    </div>
  </div>
</template>

<style scoped>
.navigation-catalog { --catalog-accent:var(--brand-orange-dark,#a74400); color:var(--brand-graphite,#313b48); font-size:1rem; line-height:1.6; container-type:inline-size; }
.catalog-crumbs { display:flex; flex-wrap:wrap; gap:.5rem; margin-bottom:1.5rem; font-size:.875rem; }
.catalog-crumbs button,.catalog-back { color:var(--catalog-accent); text-decoration:underline; text-underline-offset:3px; }
.catalog-layout { display:grid; grid-template-columns:minmax(220px,28%) minmax(0,1fr); gap:2rem; align-items:start; }
.catalog-menu { border:1px solid var(--border-color,#e1e4e9); border-radius:12px; overflow:hidden; position:sticky; top:1rem; max-height:calc(100vh - 2rem); overflow-y:auto; background:#fff; }
.catalog-menu-title {display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:1rem 1rem 0;font-weight:650;overflow-wrap:anywhere}
.catalog-menu-title span,.catalog-count {font-size:.8rem;font-weight:500;color:var(--brand-graphite,#313b48);background:var(--brand-gray-light,#f4f5f7);border-radius:20px;padding:.1rem .5rem}
.catalog-count {margin-left:.5rem}
.catalog-menu ul,.catalog-details { list-style:none; padding:0; margin:0; }
.catalog-menu li+li { border-top:1px solid var(--border-color,#e1e4e9); }
.catalog-menu button,.catalog-details button { display:block; width:100%; text-align:left; padding:1rem; overflow-wrap:anywhere; }
.catalog-menu button[aria-current] { background:var(--brand-gray-light,#f4f5f7); color:var(--catalog-accent); box-shadow:inset 3px 0 var(--catalog-accent); font-weight:650; }
.catalog-search { display:grid; gap:.5rem; padding:1rem; font-size:.875rem; }
.catalog-search input { width:100%; min-width:0; padding:.6rem; border:1px solid var(--brand-gray,#dbe0e8); border-radius:6px; font:inherit; }
.catalog-main { min-width:0; }
.catalog-summary {max-width:72ch;margin:0 0 1.5rem;font-size:1.0625rem;line-height:1.7;overflow-wrap:anywhere}
.catalog-facts {margin:0 0 1.5rem;padding:1rem 1.25rem;background:var(--brand-gray-light,#f4f5f7);border-radius:10px;border-left:3px solid var(--catalog-accent)}
.catalog-facts dt {font-size:.875rem;font-weight:650}.catalog-facts dd {margin:.25rem 0 0;white-space:pre-line;overflow-wrap:anywhere}
.catalog-body {display:flow-root;overflow-wrap:anywhere}
.catalog-body :deep(.text-block) {max-width:75ch}
.catalog-body :deep(.text-block>.text-block-title) {font-size:1.4rem;margin-bottom:.75rem}
.catalog-body :deep(.text-block+.text-block) {margin-top:1.5rem}
h2 { margin:0 0 1rem; font-size:1.75rem; font-weight:650; line-height:1.3; }
h3 { margin:1rem 0; font-size:1.4rem; font-weight:650; }
.catalog-details {display:grid;gap:.75rem;margin-bottom:1rem}
.catalog-details li {border:1px solid var(--border-color,#e1e4e9);border-radius:10px;background:#fff}
.catalog-details button {border-radius:10px;min-height:56px}
.catalog-detail-title {display:flex;justify-content:space-between;gap:1rem;font-weight:650}
.catalog-detail-title>span {color:var(--catalog-accent);flex:none}
.catalog-detail-summary,.catalog-detail-hours {display:block;margin-top:.5rem;font-size:.9rem;line-height:1.5}
.catalog-detail-hours {font-weight:550}
.catalog-detail-search {padding:0 0 1rem;max-width:36rem}
.catalog-back {display:inline-block;min-height:44px;padding:.5rem 0;text-align:left}
.catalog-mobile-back {display:none}
.catalog-menu .catalog-reset {min-height:44px;color:var(--catalog-accent);text-decoration:underline}
.catalog-details button:hover { background:var(--brand-gray-light,#f4f5f7); }
button { cursor:pointer; font:inherit; }
button:focus-visible,input:focus-visible,.catalog-menu:focus-visible,h2:focus-visible,h3:focus-visible { outline:3px solid var(--catalog-accent); outline-offset:3px; }
h2,h3,.catalog-menu {scroll-margin-block:1.5rem;overflow-wrap:anywhere}
.catalog-menu p { padding:1rem; }
@container(max-width:760px) { .catalog-layout { grid-template-columns:1fr; gap:1.25rem; } .catalog-menu {position:static;max-height:none} .catalog-menu ul { max-height:14rem; overflow:auto; } .catalog-mobile-back {display:inline-block} }
@media(max-width:760px) { .catalog-layout { grid-template-columns:1fr; gap:1.25rem; } .catalog-menu {position:static;max-height:none} .catalog-menu ul { max-height:14rem; overflow:auto; } .catalog-mobile-back {display:inline-block} }
.medical-directory .catalog-body {
  --unit-ink: var(--brand-graphite, #313b48);
  --unit-label: #ff6f15;
  line-height: 1.65;
}
.medical-directory .catalog-body :deep(.text-block) {
  max-width: 72ch;
  margin-block: 0 1.5rem;
}
.medical-directory .catalog-body :deep(.text-block-title),
.medical-directory .catalog-body :deep(.rich-text :is(h3,h4)),
.medical-directory .catalog-body :deep(.employees-heading),
.medical-directory .catalog-body :deep(h2) {
  font-size: 1.25rem;
  line-height: 1.35;
  font-weight: 650;
  color: var(--unit-ink);
  margin: 1.6rem 0 .65rem;
  text-wrap: pretty;
}
.medical-directory .catalog-body :deep(.rich-text :is(h3,h4):first-child),
.medical-directory .catalog-body :deep(.text-block-title:first-child) { margin-top: 0; }
.medical-directory .catalog-body :deep(.rich-text p) {
  margin: 0 0 .85rem;
  line-height: 1.65;
  overflow-wrap: anywhere;
}
.medical-directory .catalog-body :deep(.rich-text strong) {
  color: var(--unit-label);
  font-weight: 650;
}
.medical-directory .catalog-body :deep(.rich-text :is(ul,ol)) {
  padding-inline-start: 1.4rem;
  margin: .5rem 0 1.25rem;
}
.medical-directory .catalog-body :deep(.rich-text li + li) { margin-top: .5rem; }
.medical-directory .catalog-body :deep(.rich-text li::marker) { color: var(--unit-label); }
@container (max-width:760px) {
  .reading-unit .catalog-menu, .reading-unit .catalog-crumbs { display:none; }
  .medical-directory .catalog-tabs { gap:.375rem; margin-bottom:.625rem; }
  .medical-directory .catalog-tabs button {
    flex:1 1 7.5rem;
    padding:.5rem .25rem;
    min-height:44px;
    font-size:.9375rem;
    overflow-wrap:anywhere;
  }
  .medical-directory .catalog-count { margin-left:.25rem; padding:.1rem .25rem; }
  .medical-directory .catalog-main h2 { margin-bottom:.625rem; }
  .medical-directory .catalog-main h3 { margin-top:.5rem; }
  .medical-directory .catalog-main h2 { font-size: 1.35rem; }
  .medical-directory .catalog-main h3 { font-size: 1.25rem; }
  .medical-directory .catalog-body :deep(.rich-text :is(h3,h4)),
  .medical-directory .catalog-body :deep(.employees-heading),
  .medical-directory .catalog-body :deep(.text-block-title),
  .medical-directory .catalog-body :deep(h2) { font-size: 1.125rem; }
}
</style>
