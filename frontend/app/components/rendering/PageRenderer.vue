
<script setup>
import { compactQuery, displayLinks } from '~/shared/publicUrls.js'
import RecursiveBlockNode from './RecursiveBlockNode.vue'
import { ref, computed, onMounted, onUnmounted, provide, watch } from 'vue'
import { deviceForWidth } from '../../shared/blockStyles.js'
import { contactTabSelections } from '../../shared/contentNavigation.js'
const width = ref(1440)
const device = computed(() => deviceForWidth(width.value))
const resize = () => { width.value = window.innerWidth }
onMounted(() => { resize(); window.addEventListener('resize', resize) })
onUnmounted(() => window.removeEventListener('resize', resize))

const props = defineProps({
  blocks: { type: Array, default: () => [] },
  editorMode:Boolean, selectedId:String, catalogView:Object,
  navigationEnabled: { type:Boolean, default:true },
})
const route = useRoute()
const router = useRouter()
const hash = ref('')
const renderedBlocks = computed(() => props.editorMode ? props.blocks : displayLinks(props.blocks))
const firstVisible = computed(() => renderedBlocks.value.find(item => !item.hidden))
const navigationActive = computed(() => props.navigationEnabled && !props.editorMode)
// Read native fragment navigation as well as router navigation, including Back/Forward.
const syncHash = () => { hash.value = window.location.hash }
onMounted(() => {
  syncHash()
  window.addEventListener('hashchange',syncHash)
  window.addEventListener('popstate',syncHash)
})
onUnmounted(() => {
  window.removeEventListener('hashchange',syncHash)
  window.removeEventListener('popstate',syncHash)
})
watch(() => route.hash, () => { if (import.meta.client) syncHash() })
provide('pageBlockNavigation', {
  enabled:navigationActive, hash,
  query:computed(() => route.query),
  selectTab(key,panelId) {
    if (!navigationActive.value) return
    return router.push({path:route.path,query:{...compactQuery(route.query),...compactQuery({...contactTabSelections(props.blocks,hash.value),[key]:panelId})},hash:''})
  },
})
</script>

<template>
  <div class="preview-page">
    <main>
      <template v-for="block in renderedBlocks" :key="block.id">
        <RecursiveBlockNode
          :block="block"
          :device="device" :editor-mode="editorMode" :selected-id="selectedId" :catalog-view="catalogView"
        />
        <slot v-if="$slots['after-first'] && block === firstVisible" name="after-first" />
      </template>
    </main>
  </div>
</template>

<style scoped>
.preview-page {
  min-height: 100vh;
  color: #313b48;
  background: white;
  font-family: 'Montserrat', system-ui, sans-serif;
  font-size:16px;
  text-align: left;
  min-width: 0;
  line-height: 1.6;
}
</style>
