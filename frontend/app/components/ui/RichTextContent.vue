<script setup lang="ts">
import { resolveRichText, sanitizeRichText } from '~/utils/sanitize'

const props = defineProps<{ html?: string | null; plain?: string | null }>()
const siteTheme = inject('siteContentTheme', computed(() => false))
const content = computed(() => {
  const html = resolveRichText(props.html, props.plain)
  return siteTheme.value ? sanitizeRichText(html,true) : html
})
</script>

<template>
  <div class="rich-text-content" v-html="content" />
</template>
