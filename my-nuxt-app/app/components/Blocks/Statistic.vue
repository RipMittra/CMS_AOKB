<script setup>
import { ref, computed } from 'vue'
import StatisticsItem from './StatisticsItem.vue'
import StatisticLifeLine from '../animation/StatisticLifeLine.vue'

const props = defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})

const items = computed(() =>
  Array.isArray(props.settings?.items)
    ? props.settings.items
    : [],
)

const root = ref(null)
const revealedCount = ref(4)
</script>

<template>
  <section ref="root" class="statistic">
    <StatisticLifeLine v-if="items.length" class="stat-line" :target="root" @reveal="revealedCount = $event" />
    <div v-if="items.length" class="stat-metrics">
      <StatisticsItem
        v-for="(item, index) in items.slice(0, 4)"
        :key="item.id"
        :item="item"
        :revealed="index < revealedCount"
      />
    </div>
    <div v-if="items.length > 4" class="stat-metrics stat-extra">
      <StatisticsItem v-for="item in items.slice(4)" :key="item.id" :item="item" revealed />
    </div>
  </section>
</template>

<style scoped>
.statistic {
  display: grid;
  gap: 14px;
  width: 100%;
  padding: 28px 20px;
  --ecg-pulse: var(--brand-orange, #ff6f15);
  --ecg-track: color-mix(in srgb, var(--ecg-pulse) 34%, #dbd4ce);
  --ecg-field: color-mix(in srgb, var(--ecg-pulse) 10%, white);
  --ecg-frame: color-mix(in srgb, var(--ecg-pulse) 55%, white);
  --stat-value-color: var(--brand-graphite, #313b48);
  background: var(--brand-white, #fff);
  border: 1px solid #dbe0e8;
  border-radius: 16px;
}

.stat-metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  width: 80%;
}

@media (min-width: 651px) and (prefers-reduced-motion: no-preference) {
  .statistic > .stat-line {
    grid-area: 1 / 1;
    height: auto;
    pointer-events: none;
  }
  .stat-metrics:not(.stat-extra) {
    grid-area: 1 / 1;
    z-index: 1;
    min-height: 146px;
  }
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-width: 0;
  padding: 8px 14px;
  text-align: center;
}

.stat-item + .stat-item {
  border-left: 1px solid #e1e8ef;
}

@media (max-width: 650px) {
  .statistic { padding: 14px 10px; }
  .stat-metrics { width: 100%; grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .stat-line { order: 1; }
  .stat-item { padding-inline: 5px; }
  .stat-item:nth-child(odd) { border-left: 0; }
}
</style>
