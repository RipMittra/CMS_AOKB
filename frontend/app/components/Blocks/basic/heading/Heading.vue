<script setup>
import { computed } from 'vue'

const props = defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})

const headingLevel = computed(() =>
  ['h1', 'h2', 'h3', 'h4', 'h5', 'h6'].includes(props.settings?.level)
    ? props.settings.level
    : 'h2',
)
// Сохранённые индивидуальные размеры применяются только по явному выбору.
const headingText = computed(() => typeof props.settings.text === 'string' ? props.settings.text.trim() : '')
const headingFontSize = computed(() => {
  const size = props.settings.customHeadingStyle === true ? props.settings.fontSize : undefined
  return typeof size === 'number' && Number.isFinite(size) && size >= 12 && size <= 120
    ? `${size}px` : undefined
})
const headingAlign = computed(() => ['left', 'center', 'right', 'justify'].includes(props.settings.align) ? props.settings.align : 'left')
</script>

<template>
  <component
    v-if="headingText"
    :is="headingLevel"
    class="custom-heading"
    :class="{ 'custom-heading--standard': settings.customHeadingStyle !== true }"
    :style="{ textAlign: headingAlign, fontSize: headingFontSize }"
  >
    {{ headingText }}
  </component>
</template>

<style scoped>
.custom-heading {
  margin: 0;
  color: inherit;
  line-height: 1.2;
  font-weight:700;
  letter-spacing:-.025em;
  overflow-wrap: anywhere;
}
.custom-heading:is(h1) { font-size: clamp(26px, 3vw, 32px); }
.custom-heading:is(h2) { font-size: clamp(22px, 2.5vw, 26px); }
.custom-heading:is(h3) { font-size: clamp(19px, 2vw, 22px); font-weight: 600; }
.custom-heading:is(h4) { font-size: 18px; font-weight: 600; }
.custom-heading:is(h5) { font-size: 16px; }
.custom-heading:is(h6) { font-size: 14px; }
</style>
