<script setup>
import { publicId, tabKey } from '~/shared/publicUrls.js'
import { findBlock } from '~/shared/blocks/tree.js'
import Documents from '../../documents/Documents.vue'
import { visibleDocuments } from '~/shared/blocks/documents.js'
import { tabQueryKey, resolveContentPanel } from '~/shared/contentNavigation.js'

const props = defineProps({ panels: {type:Array,default:()=>[]}, selectedId: String, blockId:String, editorMode:Boolean })
const navigation = inject('pageBlockNavigation',null)
const prefix = useId()
const tablist = ref(null)
const activeId = ref(null)
const visiblePanels = computed(() => props.panels.filter(panel => !panel.hidden))
const documentLibrary = computed(() => props.blockId === 'v3-documents')
const archive = computed(() => (props.blockId === 'sp-archive' || documentLibrary.value) && !props.editorMode)
const search = ref('')
const normalize = value => String(value).toLowerCase().replaceAll('ё', 'е').replace(/[^а-яa-z0-9]+/gu, ' ').trim()
const query = computed(() => normalize(search.value))
const results = computed(() => {
  if (!archive.value || !query.value) return []
  const words = query.value.split(' ')
  return visiblePanels.value.flatMap(panel => {
    const title = panel.settings?.title || ''
    const items = (panel.children ?? [])
      .filter(child => !child.hidden && child.type === 'documents')
      .flatMap(child => visibleDocuments(child.settings))
      .filter(item => {
        const label = normalize(title + ' ' + item.title)
        return words.every(word => {
          // «Лицензия» должна находить и «Выписку из реестра лицензий».
          if (documentLibrary.value && /^лицензи(я|и|й|ю|ей|ям|ями|ях)$/.test(word))
            return normalize(item.title).includes('лицензи')
          return label.includes(word)
        })
      })
    return items.length ? [{ id: panel.id, title, items }] : []
  })
})
const resultCount = computed(() => results.value.reduce((sum, group) => sum + group.items.length, 0))
const urlEnabled = computed(() => Boolean(navigation?.enabled.value && !props.editorMode && props.blockId))
const active = computed(() => urlEnabled.value
  ? resolveContentPanel(props.panels,navigation.query.value[tabKey(props.blockId)] ?? navigation.query.value[tabQueryKey(props.blockId)],navigation.hash.value)
  : visiblePanels.value.find(panel => panel.id === activeId.value) ?? visiblePanels.value[0])

if (props.blockId && tabKey(props.blockId) === 'place') {
  provide('contactMapOpc', computed(() => !!active.value && publicId(active.value.id) === 'opc'))
}

function selectPanel(panel) {
  if (!panel || panel.hidden) return
  if (urlEnabled.value) return navigation.selectTab(tabQueryKey(props.blockId),panel.id)
  activeId.value = panel.id
}

watch(() => props.selectedId, (id) => {
  if (!props.editorMode || !id) return
  const panel = visiblePanels.value.find(item => findBlock([item], id))
  if (panel) activeId.value = panel.id
}, { immediate: true })

function navigate(event, index) {
  const count = visiblePanels.value.length
  const positions = { ArrowLeft: (index + count - 1) % count, ArrowRight: (index + 1) % count, Home: 0, End: count - 1 }
  if (!Object.hasOwn(positions, event.key)) return
  event.preventDefault()
  const target = positions[event.key]
  selectPanel(visiblePanels.value[target])
  tablist.value?.querySelectorAll('button')[target]?.focus()
}
</script>

<template>
  <div v-if="active" :class="{ 'letters-archive': archive, 'document-library': documentLibrary, 'specialist-topics': ['topics-specialists','v3-about','v3-history','v3-structure','v3-rights','v3-care'].includes(blockId) }">
    <div v-if="archive" class="archive-search">
      <label :for="prefix + '-search'">{{ documentLibrary ? 'Поиск по всем категориям документов' : 'Поиск по всем годам' }}</label>
      <input :id="prefix + '-search'" v-model="search" type="search" :placeholder="documentLibrary ? 'Название, номер или год' : 'Название, автор или год'" @keydown.esc="search = ''">
      <span role="status">{{ query ? (documentLibrary ? 'Найдено документов — ' : 'Найдено писем — ') + resultCount : '' }}</span>
    </div>
    <div v-if="archive && query" class="archive-results">
      <p v-if="!resultCount">{{ documentLibrary ? 'Попробуйте указать часть названия или номер документа.' : 'Попробуйте указать фамилию автора или часть названия.' }}</p>
      <Documents v-for="group in results" :key="group.id" :settings="group" />
    </div>
    <div v-else>
    <div ref="tablist" class="content-tabs site-tabs" role="tablist" aria-label="Разделы страницы">
      <button
        v-for="(panel, index) in visiblePanels"
        :id="`${prefix}-tab-${index}`"
        :key="panel.id"
        type="button"
        role="tab"
        :aria-controls="`${prefix}-panel-${index}`"
        :aria-selected="panel.id === active.id"
        :tabindex="panel.id === active.id ? 0 : -1"
        @click="selectPanel(panel)"
        @keydown="navigate($event, index)"
      >{{ panel.settings?.title || `Раздел ${index + 1}` }}</button>
    </div>
    <div
      v-for="(panel, index) in visiblePanels"
      v-show="panel.id === active.id"
      :id="`${prefix}-panel-${index}`"
      :key="panel.id"
      :aria-labelledby="`${prefix}-tab-${index}`"
      role="tabpanel"
      tabindex="0"
    >
      <slot :panel="panel" />
    </div>
    </div>
  </div>
</template>

<style scoped>
.archive-results { display: grid; grid-template-columns: minmax(0, 1fr); gap: 28px; }
.letters-archive .content-tabs { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); }
.document-library .content-tabs { grid-template-columns: repeat(3, minmax(0, 1fr)); }
@media (max-width: 860px) {
  .document-library .content-tabs { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 580px) {
  .letters-archive.document-library .content-tabs { grid-template-columns: minmax(0,1fr); }
  .document-library .content-tabs button { text-align: left; }
}
.letters-archive .content-tabs button, .specialist-topics .content-tabs button { min-height: 44px; overflow-wrap: anywhere; }
@media (max-width: 860px) {
  .specialist-topics .content-tabs > :last-child:nth-child(odd) { grid-column: 1 / -1; }
  .specialist-topics .content-tabs { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 580px) {
  .specialist-topics .content-tabs { grid-template-columns: minmax(0, 1fr); }
  .specialist-topics .content-tabs button { text-align: left; }
  .letters-archive .content-tabs { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .letters-archive :deep(.document-icon) { display: none; }
  .letters-archive :deep(.document-item) { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 8px; padding: 12px 12px 6px; }
  .letters-archive :deep(.document-info) { display: contents; }
  .letters-archive :deep(.document-title) { grid-column: 1 / -1; }
  .letters-archive :deep(.document-format) { align-self: center; }
  .letters-archive :deep(.document-actions) { width: auto; }
}
.archive-search { display: grid; gap: .5rem; margin-bottom: 1rem; font-weight: 600; }
.archive-search input { width: 100%; min-width: 0; min-height: 44px; padding: 10px 12px; font: inherit; font-weight: 400; border: 1px solid #728096; border-radius: 6px; background: var(--color-background, white); color: inherit; }
.archive-search input:focus-visible { outline: 2px solid #17679b; outline-offset: 2px; }
</style>
