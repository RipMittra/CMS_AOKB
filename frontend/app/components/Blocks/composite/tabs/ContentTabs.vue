<script setup>
import { findBlock } from '~/shared/blocks/tree.js'
import { tabQueryKey, resolveContentPanel } from '~/shared/contentNavigation.js'

const props = defineProps({ panels: {type:Array,default:()=>[]}, selectedId: String, blockId:String, editorMode:Boolean })
const navigation = inject('pageBlockNavigation',null)
const prefix = useId()
const tablist = ref(null)
const activeId = ref(null)
const visiblePanels = computed(() => props.panels.filter(panel => !panel.hidden))
const urlEnabled = computed(() => Boolean(navigation?.enabled.value && !props.editorMode && props.blockId))
const active = computed(() => urlEnabled.value
  ? resolveContentPanel(props.panels,navigation.query.value[tabQueryKey(props.blockId)],navigation.hash.value)
  : visiblePanels.value.find(panel => panel.id === activeId.value) ?? visiblePanels.value[0])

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
  <div v-if="active">
    <div ref="tablist" class="content-tabs" role="tablist" aria-label="Разделы страницы">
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
</template>

<style scoped>
.content-tabs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; border: 0; min-width: 0; }
button { padding: 10px 14px; border: 1px solid #dbe0e8; border-radius: 6px; background: #f4f5f7; color: #313b48; }
button[aria-selected="true"] { background: #ff6f15; border-color: #ff6f15; font-weight: 700; }
button:focus-visible { outline: 2px solid #17679b; outline-offset: 2px; }
</style>
