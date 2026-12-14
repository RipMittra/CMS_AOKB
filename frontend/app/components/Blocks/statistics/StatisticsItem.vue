<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  item: { label?: string; value?: number | string; suffix?: string; icon?: string }
  revealed: boolean
}>()

const icons = new Map([
  ['patients', 'i-tabler-users'],
  ['operations', 'i-tabler-cut'],
  ['employees', 'i-tabler-stethoscope'],
  ['beds', 'i-tabler-bed'],
])
const icon = computed(() => icons.get(props.item.icon ?? '') ?? 'i-tabler-bed')
const value = computed(() => Math.max(0, Number(props.item.value) || 0).toLocaleString('ru-RU'))
</script>

<template>
  <div class="stat-item">
    <div class="stat-content" :class="{ 'is-revealed': revealed }">
      <div class="stat-icon" aria-hidden="true">
        <UIcon :name="icon" :size="30" mode="svg" />
      </div>
      <div class="stat-label">{{ item.label }}</div>
      <div class="stat-value">
        {{ value }}
        <span v-if="item.suffix">{{ item.suffix }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.stat-content {
  display: grid;
  justify-items: center;
  align-content: start;
  gap: 8px;
  width: 100%;
}
.stat-icon {
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: var(--ecg-field, #fff0e5);
  color: var(--brand-graphite, #313b48);
}
.stat-label {
  color: var(--stat-label-color, #ff6f15);
  font-weight: 700;
  font-size: 14px;
  overflow-wrap: anywhere;
}
.stat-value {
  max-width: 100%;
  color: var(--stat-value-color, #354452);
  font-size: clamp(20px, 3vw, 36px);
  font-weight: 700;
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}
.stat-value span { font-size: .65em; }
@media (prefers-reduced-motion: no-preference) {
  .stat-content { opacity: 0; transform: translateY(10px) scale(.97); }
  .stat-content.is-revealed {
    opacity: 1;
    transform: none;
    transition: opacity 420ms ease-out, transform 420ms ease-out;
  }
}
@media (max-width: 650px) {
  .stat-content, .stat-content.is-revealed { opacity: 1; transform: none; transition: none; }
  .stat-icon { width: 42px; height: 42px; }
  .stat-label { font-size: 13px; }
}
</style>
