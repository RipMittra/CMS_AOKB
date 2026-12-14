<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { usePageBuilder } from '~/composables/usePageBuilder'
import PageRenderer from '~/components/rendering/PageRenderer.vue'
import SiteShell from '~/components/site/SiteShell.vue'

const props = defineProps({
  pageId: {
    type: String,
    default: null,
  },
  showBuilderLink: {
    type: Boolean,
    default: true,
  },
})

const { currentPageId } = usePageBuilder()

const selectedPageId = computed(
  () => props.pageId ?? currentPageId.value,
)

const { blocks } = usePageBuilder(selectedPageId)
const previewBlocks = useNewsPreviewBlocks(blocks)
</script>

<template>
  <div class="preview-view">
    <SiteShell><PageRenderer :blocks="previewBlocks" /></SiteShell>

    <RouterLink
      v-if="showBuilderLink"
      to="/builder"
      class="back-to-builder"
    >
      Вернуться в конструктор
    </RouterLink>
  </div>
</template>

<style scoped>
.back-to-builder {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 100;
  padding: 12px 18px;
  border: 2px solid #252d37;
  border-radius: 8px;
  background: #f36b0a;
  color: #252d37;
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
  box-shadow: 0 4px 18px #0002;
}
</style>
