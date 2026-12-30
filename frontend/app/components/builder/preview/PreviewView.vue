<script setup>
import { isContactsPage } from '~/shared/contactDirectory.js'
import { computed, nextTick, provide } from 'vue'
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

const { currentPageId, pages } = usePageBuilder()
const route = useRoute()
const router = useRouter()
const requestedPage = computed(() => pages.value.find(page => page.id === route.query.page || (page.backendStore === 'cms-v1' && 'cms-' + page.backendId === route.query.page)))

const selectedPageId = computed(
  () => props.pageId ?? requestedPage.value?.id ?? currentPageId.value,
)

const { blocks, page } = usePageBuilder(selectedPageId)
provide('isContactsPage', computed(() => isContactsPage(page.value)))
const previewBlocks = useNewsPreviewBlocks(blocks)

// Draft navigation is confined to the authenticated editor preview. Stored links
// retain their final public URLs and the public renderer is unchanged.
async function navigateDraft(event) {
  if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
  const anchor = event.target?.closest?.('a[href]')
  if (!anchor || anchor.target === '_blank' || anchor.hasAttribute('download')) return
  const destination = new URL(anchor.href, window.location.href)
  if (destination.origin !== window.location.origin) return
  const path = destination.pathname.replace(/\/$/, '') || '/'
  if (path === '/employee' && destination.searchParams.get('id')) {
    event.preventDefault()
    return router.push({ path: '/employee-preview', query: { id: destination.searchParams.get('id') } })
  }
  const page = pages.value.find(item => (item.draftPath?.replace(/\/$/, '') || '/') === path && item.backendStore === 'cms-v1')
  if (!page) return
  event.preventDefault()
  await router.push({ path: '/preview', query: { ...Object.fromEntries(destination.searchParams), page: page.id }, hash: destination.hash })
  await nextTick()
  if (!destination.hash) window.scrollTo({ top: 0 })
}
</script>

<template>
  <div class="preview-view" @click.capture="navigateDraft">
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
