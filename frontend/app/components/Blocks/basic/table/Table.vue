<script setup>
import { computed } from 'vue'

const props = defineProps({ settings: { type: Object, required: true } })
const rows = computed(() => props.settings.rows ?? [])
const header = computed(() => props.settings.header ? rows.value[0] : null)
const body = computed(() => header.value ? rows.value.slice(1) : rows.value)
const schedule = computed(() => header.value?.length > 3 &&
  header.value.slice(0, 3).join('|') === 'Должность|Специалист|Место приёма')
</script>

<template>
  <div class="table-scroll" :class="{ schedule }" role="region" :aria-label="settings.caption || 'Таблица'" tabindex="0">
    <table>
      <caption v-if="settings.caption">{{ settings.caption }}</caption>
      <thead v-if="header">
        <tr><th v-for="(cell, index) in header" :key="index" scope="col">{{ cell }}</th></tr>
      </thead>
      <tbody>
        <tr v-for="(row, index) in body" :key="index">
          <td v-for="(cell, column) in row" :key="column">
            <span v-if="schedule && column >= 3" class="weekday" aria-hidden="true">{{ header[column] }}</span>
            {{ cell }}
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.table-scroll { max-width: 100%; overflow-x: auto; }
.table-scroll:focus-visible { outline: 2px solid #17679b; outline-offset: 3px; }
table { border-collapse: collapse; width: 100%; color: inherit; }
td, th { min-width: 8ch; border: 1px solid #dbe0e8; padding: 12px; text-align: inherit; overflow-wrap: anywhere; }
th { background: #f4f5f7; }
caption { text-align: left; padding-bottom: 12px; font-weight: 600; }
@media (max-width: 600px) { td, th { padding: 8px; } }
.schedule { container-type: inline-size; }
.weekday { display: none; }
.schedule :is(th, td) { padding: 8px; font-size: 0.9rem; }
.schedule td:nth-child(2) { font-weight: 650; color: #15557d; }
.schedule td:nth-child(n+4) { font-variant-numeric: tabular-nums; }
@container (max-width: 1150px) {
  .schedule table, .schedule caption { display: block; }
  .schedule thead { position: absolute; clip-path: inset(50%); width: 1px; height: 1px; overflow: hidden; }
  .schedule tbody {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
    gap: 1rem;
  }
  .schedule tr {
    display: flex;
    flex-direction: column;
    padding: 1rem;
    border: 1px solid #dbe0e8;
    border-radius: 12px;
  }
  .schedule td { padding: 0 0 4px; border: 0; text-align: left; }
  .schedule td:nth-child(2) { order: -1; font-size: 1.05rem; }
  .schedule td:nth-child(3) { margin-bottom: 12px; }
  .schedule td:nth-child(n+4) {
    display: grid;
    grid-template-columns: auto 1fr;
    gap: 8px;
    text-align: right;
    padding: 5px 0;
    border-top: 1px solid #e3eaf0;
  }
  .weekday { display: block; color: #475b70; }
}
</style>
