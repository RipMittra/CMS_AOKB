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
.rich-text:has(p:is([data-text-align="justify"], [style*="justify"])) {
  container-type: inline-size;
}
@container (max-width: 40rem) {
  .rich-text :deep(p:is([data-text-align="justify"], [style*="justify"])) {
    text-align: left !important;
  }
}
</style>
