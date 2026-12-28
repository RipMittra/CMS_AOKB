<script setup lang="ts">
import { computed, inject } from 'vue'
import RichTextContent from '~/components/ui/RichTextContent.vue'
import type { TextBlockSettings } from './Defaults'

const props = defineProps<{ settings: Partial<TextBlockSettings> }>()

const accent = computed(() => props.settings.accent ?? (props.settings.presentation === 'lead'))
const align = computed(() => props.settings.align ?? 'left')
const catalogHeadingLevel = inject<Readonly<{ value: number }> | null>('catalogHeadingLevel', null)
const medicalDirectory = inject<Readonly<{ value: boolean }> | null>('medicalDirectory', null)
// Keep hours together even on a narrow screen. Leave tags, URLs and stored text intact.
const descriptionHtml = computed(() => {
  const source = props.settings.descriptionHtml
  if (!medicalDirectory?.value || !source) return source
  return source.replace(/<[^>]*>|\b(\d{1,2}[:.]\d{2})\s*[-–—]\s*(\d{1,2}[:.]\d{2})\b/g,
    (match, start, end) => start ? `${start}\u2060–\u2060${end}` : match)
})
const headingLevel = computed(() => catalogHeadingLevel?.value === 4 ? 4 : catalogHeadingLevel?.value === 3 ? 3 : 2)
</script>

<template>
  <section class="text-block" :class="{ 'text-block--accent': accent }">
    <!-- Заголовок блока получает выравнивание из настроек блока -->
    <component :is="`h${headingLevel}`" v-if="settings.title" class="text-block-title" :style="{ textAlign: align }">
      {{ settings.title }}
    </component>

    <!--
      Контейнер получает выравнивание по умолчанию.
      Если внутри есть элементы с инлайн-стилями, они переопределят его.
    -->
    <RichTextContent class="rich-text" :style="{ textAlign: align }" :html="descriptionHtml" :plain="settings.description" />
  </section>
</template>

<style scoped>
.text-block { min-width: 0; }
.text-block--accent {
  padding: 20px 24px;
  border-left: 3px solid var(--brand-orange);
  border-radius: 12px;
  background: #eff4f7;
}
.text-block--accent .rich-text { color: #4f6271; }
@media (max-width: 700px) { .text-block--accent { padding: 16px 18px; } }
.text-block-title {
  margin: 0 0 10px;
  color: inherit;
  font-size: 30px;
  font-weight: 650;
  line-height: 1.3;
}
.rich-text { overflow-wrap: anywhere; line-height: 1.6; }
.rich-text :deep(p) { margin: 0 0 0.7em; }
.rich-text :deep(p:last-child) { margin-bottom: 0; }
.rich-text :deep(h1) { font-size: 1.8em; font-weight: 700; margin: 0.8em 0 0.4em; }
.rich-text :deep(h2) { font-size: 1.45em; font-weight: 700; margin: 0.8em 0 0.4em; }
.rich-text :deep(h3) { font-size: 1.2em; font-weight: 700; margin: 0.8em 0 0.4em; }
.rich-text :deep(h4) { font-size: 1.1em; font-weight: 700; margin: 0.8em 0 0.4em; }
.rich-text :deep(ul) { list-style: disc; padding-left: 1.5em; }
.rich-text :deep(ol) { list-style: decimal; padding-left: 1.5em; }
.rich-text :deep(blockquote) { border-left: 3px solid #8aa8bc; padding-left: 12px; }
.rich-text :deep(a) { color: #17679b; text-decoration: underline; }
</style>
