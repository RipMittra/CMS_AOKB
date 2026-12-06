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

<style scoped>
.rich-text-content { overflow-wrap: anywhere; }
.rich-text-content :deep(strong),
.rich-text-content :deep(b) { color:var(--brand-orange, #ff6f15); }
.rich-text-content :deep([data-text-align="left"]) { text-align:left; }
.rich-text-content :deep([data-text-align="center"]) { text-align:center; }
.rich-text-content :deep([data-text-align="right"]) { text-align:right; }
.rich-text-content :deep([data-text-align="justify"]) { text-align:justify; }
.rich-text-content :deep(ul) { list-style: disc; padding-inline-start: 1.5em; }
.rich-text-content :deep(ol) { list-style: decimal; padding-inline-start: 1.5em; }
.rich-text-content :deep(a) { color: #17679b; text-decoration: underline; }
.rich-text-content :deep(mark) { background: #ffe8a3; color: #313b48; }
</style>
