<script setup lang="ts">
import { computed, inject } from 'vue'
import RichTextContent from '~/components/ui/RichTextContent.vue'
import type { TextBlockSettings } from './Defaults'

const props = defineProps<{ settings: Partial<TextBlockSettings> }>()

const align = computed(() => props.settings.align ?? 'left')
const catalogHeadingLevel = inject<Readonly<{ value: number }> | null>('catalogHeadingLevel', null)
const headingLevel = computed(() => catalogHeadingLevel?.value === 4 ? 4 : catalogHeadingLevel?.value === 3 ? 3 : 2)
</script>

<template>
  <section class="text-block">
    <!-- Заголовок блока получает выравнивание из настроек блока -->
    <component :is="`h${headingLevel}`" v-if="settings.title" class="text-block-title" :style="{ textAlign: align }">
      {{ settings.title }}
    </component>

    <!-- 
      Контейнер получает выравнивание по умолчанию. 
      Если внутри есть элементы с инлайн-стилями, они переопределят его.
    -->
    <RichTextContent class="rich-text" :style="{ textAlign: align }" :html="settings.descriptionHtml" :plain="settings.description" />
  </section>
</template>

<style scoped>
.text-block-title {
  margin: 0 0 10px;
  color: inherit;
  font-size: 30px;
  font-weight: 650;
  line-height: 1.3;
}
.rich-text { overflow-wrap: anywhere; line-height: 1.6; }
.rich-text :deep(p) { margin: 0 0 0.7em; }
.rich-text :deep(h1) { font-size: 1.8em; font-weight: 700; margin: 0.8em 0 0.4em; }
.rich-text :deep(h2) { font-size: 1.45em; font-weight: 700; margin: 0.8em 0 0.4em; }
.rich-text :deep(h3) { font-size: 1.2em; font-weight: 700; margin: 0.8em 0 0.4em; }
.rich-text :deep(h4) { font-size: 1.1em; font-weight: 700; margin: 0.8em 0 0.4em; }
.rich-text :deep(ul) { list-style: disc; padding-left: 1.5em; }
.rich-text :deep(ol) { list-style: decimal; padding-left: 1.5em; }
.rich-text :deep(blockquote) { border-left: 3px solid #8aa8bc; padding-left: 12px; }
.rich-text :deep(a) { color: #17679b; text-decoration: underline; }
</style>
