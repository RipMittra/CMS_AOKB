<script setup>
import { computed } from 'vue'
import ColorPicker from '../../../ui/ColorPicker.vue'
import { TILE_COLORS, TILE_SIZES, tileColor, tileGrid, tileItems } from '../../../../shared/blocks/infoTiles.js'

const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting', 'reset-grid'])
const items = computed(() => tileItems(props.settings))
const grid = computed(() => tileGrid(props.settings))

function setColor(index, key, value) {
  const next = items.value.map((item, i) => {
    if (index !== i) return item
    const tile = { ...item }
    if (value) tile[key] = value
    else delete tile[key]
    return tile
  })
  emit('update-setting', 'items', next)
}
</script>

<template>
  <p v-if="settings.displayMode === 'list'" class="hint">Список по группам использует общий стиль сайта.</p>
  <template v-else>
  <details open>
    <summary>Сетка плиток</summary>
    <p class="hint">Базовое число колонок действует на ширине свыше 900 px. До 900 px — две колонки, до 560 px — одна. Сохранённые настройки устройств имеют приоритет на ширине свыше 900 px.</p>
    <div class="grid-fields">
      <label>Базовое число колонок
        <select :value="grid.columns" @change="emit('update-setting', 'columns', Number($event.target.value))">
          <option v-for="n in 4" :key="n" :value="n">{{ n }}</option>
        </select>
      </label>
      <label>Размер плиток
        <select :value="grid.size" @change="emit('update-setting', 'tileSize', $event.target.value)">
          <option v-for="(label, size) in TILE_SIZES" :key="size" :value="size">{{ label }}</option>
        </select>
      </label>
    </div>
    <button v-if="settings.columns != null || settings.tileSize != null" type="button" class="editor-button editor-button--compact"
      @click="emit('reset-grid')">Сбросить сетку и размер</button>
  </details>

  <details v-if="items.length">
    <summary>Цвета отдельных плиток</summary>
    <details v-for="(tile, index) in items" :key="tile.id ?? index" class="aokb-item-group">
      <summary class="aokb-item-summary">Плитка {{ index + 1 }} · {{ tile.title || 'Без названия' }}</summary>
      <div class="aokb-item-body">
        <div v-for="(definition, key) in TILE_COLORS" :key="key">
          <ColorPicker :label="definition.label" :model-value="typeof tile[key] === 'string' ? tile[key] : undefined" :fallback="tileColor(tile, key)"
            @update:model-value="setColor(index, key, $event)" />
          <button v-if="tile[key] != null" type="button" class="editor-button editor-button--compact"
            @click="setColor(index, key, '')">Сбросить: {{ definition.label.toLowerCase() }}</button>
        </div>
      </div>
    </details>
  </details>
  </template>
</template>

<style scoped>
details { min-width: 0; border: 1px solid var(--aokb-line); border-radius: var(--aokb-card-radius); padding: 8px; }
details.aokb-item-group { padding: 0; margin-top: 8px; }
summary { cursor: pointer; font-size: 13px; font-weight: 600; }
.grid-fields { display: grid; gap: 8px; margin: 8px 0; }
.grid-fields label { display: grid; gap: 4px; }
.hint { margin: 6px 0; color: var(--aokb-muted); font-size: 12px; }
</style>
