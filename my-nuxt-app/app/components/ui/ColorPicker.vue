<script setup>
const props = defineProps({
  modelValue: { type: String, default: '' },
  fallback: { type: String, default: '#313b48' },
  label: { type: String, required: true },
})
const emit = defineEmits(['update:modelValue'])
const swatches = [
  ['Графитовый', '#313b48'], ['Синий', '#17679b'], ['Оранжевый', '#ff6f15'],
  ['Тёмно-красный', '#9b2424'], ['Зелёный', '#267349'], ['Белый', '#ffffff'],
]
function opaqueColor(value) {
  if (/^#[0-9a-f]{3,4}$/i.test(value)) return '#' + [...value.slice(1, 4)].map(char => char + char).join('')
  return /^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(value) ? value.slice(0, 7) : undefined
}
const color = computed(() => opaqueColor(props.modelValue) ?? opaqueColor(props.fallback) ?? '#313b48')
</script>

<template>
  <div class="color-picker" role="group" :aria-label="label">
    <label class="color-choice">
      <input type="color" :value="color" @change="emit('update:modelValue', $event.target.value)" />
      <span>{{ label }}</span>
    </label>
    <div class="swatches">
      <button
        v-for="[name, value] in swatches" :key="value" type="button"
        :title="name" :aria-label="name" :aria-pressed="modelValue.toLowerCase() === value"
        :style="{ backgroundColor: value }" @mousedown.prevent
        @click="emit('update:modelValue', value)"
      />
    </div>
  </div>
</template>

<style scoped>
.color-picker { display: grid; gap: 6px; min-width: 0; }
.color-choice { display: flex; align-items: center; gap: 8px; cursor: pointer; font-size: 12px; }
.color-choice input[type="color"] { flex: 0 0 36px; width: 36px; height: 32px; padding: 2px; border-radius: 5px; cursor: pointer; }
.swatches { display: flex; flex-wrap: wrap; gap: 6px; }
.swatches button { width: 25px; height: 25px; border: 1px solid #aab5c1; border-radius: 4px; cursor: pointer; }
.swatches button[aria-pressed="true"], :focus-visible { outline: 2px solid #17679b; outline-offset: 2px; }
</style>
