<script setup>
import { computed } from 'vue'

const props = defineProps({ settings: { type: Object, required: true } })
const rows = computed(() => props.settings.rows ?? [])
const header = computed(() => props.settings.header ? rows.value[0] : null)
const body = computed(() => header.value ? rows.value.slice(1) : rows.value)
</script>

<template>
  <div class="table-scroll" role="region" :aria-label="settings.caption || 'Таблица'" tabindex="0">
    <table>
      <caption v-if="settings.caption">{{ settings.caption }}</caption>
      <thead v-if="header">
        <tr><th v-for="(cell, index) in header" :key="index" scope="col">{{ cell }}</th></tr>
      </thead>
      <tbody>
        <tr v-for="(row, index) in body" :key="index">
          <td v-for="(cell, column) in row" :key="column">{{ cell }}</td>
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
</style>
