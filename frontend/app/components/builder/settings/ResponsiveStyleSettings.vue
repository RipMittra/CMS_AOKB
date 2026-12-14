<script setup>
import { computed, ref } from 'vue'
import { dimension, effectiveSettings, gridLayoutForDevice, readLayout } from '../../../shared/blockStyles.js'
import { STYLE_PRESETS, applyStylePreset } from '../../../shared/editorDesign.js'
import { blockStyleProfile } from '../../../shared/blocks/styleProfiles.js'
import ColorPicker from '../../ui/ColorPicker.vue'
import SpacingControl from './SpacingControl.vue'
import InfoTilesStyleSettings from '../../Blocks/visual/info-tiles/InfoTilesStyleSettings.vue'

const props = defineProps({
  settings: { type: Object, required: true },
  blockType: String,
})
const emit = defineEmits(['replace-settings', 'update-setting'])
const target = defineModel('device', { default: 'base' })
const error = ref('')
const spacingKind = ref('padding')
const current = computed(() => target.value === 'base'
  ? props.settings
  : props.settings.responsive?.[target.value] ?? {})
const resolved = computed(() => effectiveSettings(props.settings, target.value))
const profile = computed(() => blockStyleProfile(props.blockType))
const hasColumns = computed(() => profile.value.grid)
const grid = computed(() => gridLayoutForDevice(props.blockType, props.settings, target.value))
const sizes = {
  width: 'Ширина', minWidth: 'Мин. ширина', maxWidth: 'Макс. ширина',
  height: 'Высота', minHeight: 'Мин. высота', maxHeight: 'Макс. высота',
}
const textKeys = ['fontSize', 'textColor', 'align']
const geometryKeys = [...Object.keys(sizes), 'backgroundColor', 'borderWidth', 'borderRadius', 'borderColor', 'borderStyle',
  'shadow', 'padding', 'paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft',
  'marginTop', 'marginRight', 'marginBottom', 'marginLeft']

function commit(next) {
  emit('replace-settings', target.value === 'base'
    ? next
    : { ...props.settings, responsive: { ...props.settings.responsive, [target.value]: next } })
}

function update(keys, value, kind = 'select') {
  error.value = ''
  if (kind === 'size' && value !== '' && !dimension(value)) {
    error.value = 'Введите число в пикселях или размер с единицей: %, px, rem, vh, vw. Можно выбрать «Авто».'
    return
  }
  if (kind === 'number' && value !== '' && (!Number.isFinite(Number(value)) || Number(value) < 0)) {
    error.value = 'Введите неотрицательное число.'
    return
  }
  const next = { ...current.value }
  for (const key of Array.isArray(keys) ? keys : [keys]) {
    if (value === '') delete next[key]
    else next[key] = kind === 'number' ? Number(value) : value
  }
  commit(next)
}

function updateSize(key, value) {
  const clean = value.trim()
  update(key, /^\d+(\.\d+)?$/.test(clean) ? Number(clean) : clean, 'size')
}

function updateLayout(key, value) {
  const next = { ...current.value }
  const layout = { ...readLayout(next.layout) }
  delete next[key]
  if (value === '') {
    delete layout[key]
  } else {
    const number = Number(value)
    if (!Number.isFinite(number)) return
    layout[key] = Math.min(key === 'columns' ? 4 : 96, Math.max(key === 'columns' ? 1 : 0, Math.round(number)))
  }
  if (Object.keys(layout).length) next.layout = layout
  else delete next.layout
  commit(next)
}

function applyPreset(key) {
  const next = applyStylePreset(current.value, key)
  if (!profile.value.typography) {
    if (current.value.textColor === undefined) delete next.textColor
    else next.textColor = current.value.textColor
  }
  commit(next)
}

function resetTileGrid() {
  const { columns, tileSize, ...next } = props.settings
  commit(next)
}

function reset() {
  const next = { ...current.value }
  const keys = [...textKeys, ...geometryKeys]
  for (const key of keys) delete next[key]
  if (hasColumns.value) {
    if (next.layout) {
      const { columns, gap, ...layout } = readLayout(next.layout)
      if (Object.keys(layout).length) next.layout = layout
      else delete next.layout
    }
    delete next.columns
    delete next.gap
  }
  commit(next)
}
</script>

<template>
  <section class="appearance">
    <label class="device-label">Применить к
      <select v-model="target">
        <option value="base">Базовый стиль</option><option value="desktop">ПК</option>
        <option value="tablet">Планшету</option><option value="mobile">Телефону</option>
      </select>
    </label>
    <p v-if="target !== 'base'" class="hint">Пустые поля используют базовые или автоматические значения.</p>
    <p v-if="error" role="alert">{{ error }}</p>

    <details v-if="profile.typography" open>
      <summary>{{ profile.typography }}</summary>
      <p v-if="profile.hint" class="hint">{{ profile.hint }}</p>
      <ColorPicker :label="profile.color" :model-value="current.textColor" :fallback="resolved.textColor" @update:model-value="update('textColor', $event)" />
      <button v-if="current.textColor !== undefined" class="editor-button editor-button--compact reset-field" type="button" @click="update('textColor', '')">Сбросить цвет текста</button>
      <div class="field-grid">
        <label>{{ profile.fontSize }}
          <input type="number" min="0" :value="current.fontSize ?? ''" :placeholder="String(resolved.fontSize ?? profile.fontSizeDefault ?? 'По умолчанию')" @change="update('fontSize', $event.target.value, 'number')" />
        </label>
        <label>{{ profile.align }}
          <select :value="current.align ?? ''" @change="update('align', $event.target.value)">
            <option value="">{{ target === 'base' ? (profile.alignDefault === 'center' ? 'По центру (по умолчанию)' : 'По умолчанию') : 'Наследовать' }}</option><option value="left">Слева</option>
            <option value="center">По центру</option><option value="right">Справа</option>
            <option v-if="!profile.noJustify || current.align === 'justify'" value="justify">По ширине</option>
          </select>
        </label>
      </div>
    </details>

      <details open>
        <summary>Отступы</summary>
        <div class="segments" role="group" aria-label="Тип отступа">
          <button class="editor-button editor-button--compact" type="button" :aria-pressed="spacingKind === 'padding'" @click="spacingKind = 'padding'">Внутренние</button>
          <button class="editor-button editor-button--compact" type="button" :aria-pressed="spacingKind === 'margin'" @click="spacingKind = 'margin'">Внешние</button>
        </div>
        <SpacingControl :key="spacingKind" :kind="spacingKind" :current="current" :resolved="resolved" @change="(keys, value) => update(keys, value, 'number')" />
      </details>
      <details v-if="hasColumns" open>
        <summary>Колонки</summary>
        <div class="segments" role="group" aria-label="Количество колонок">
          <button class="editor-button editor-button--compact" v-for="count in [1, 2, 3, 4]" :key="count" type="button" :aria-pressed="grid.columns === count" @click="updateLayout('columns', count)">{{ count }}</button>
          <button class="editor-button editor-button--compact" type="button" @click="updateLayout('columns', '')">Сбросить</button>
        </div>
        <p v-if="target !== 'desktop' && (target === 'base' || (current.layout?.columns ?? current.columns) == null)" class="hint">
          При ширине до 700 px включительно сетка по умолчанию перестраивается в одну колонку. Чтобы изменить это, задайте число колонок для устройства.
        </p>
        <label>Расстояние между колонками, px
          <input type="number" min="0" max="96" :value="current.layout?.gap ?? current.gap ?? ''" :placeholder="String(grid.gap)" @change="updateLayout('gap', $event.target.value)" />
        </label>
        <div class="segments" role="group" aria-label="Быстрый выбор расстояния">
          <button v-if="(current.layout?.gap ?? current.gap) != null" class="editor-button editor-button--compact" type="button" @click="updateLayout('gap', '')">Сбросить расстояние</button>
          <button class="editor-button editor-button--compact" v-for="value in [0, 8, 16, 24, 32]" :key="value" type="button" @click="updateLayout('gap', value)">{{ value }}</button>
        </div>
      </details>
      <details>
        <summary>Размеры блока</summary>
        <div class="segments">
          <button class="editor-button editor-button--compact" type="button" @click="updateSize('width', 'auto')">Ширина авто</button>
          <button class="editor-button editor-button--compact" type="button" @click="updateSize('width', '100%')">На всю ширину</button>
        </div>
        <div class="field-grid">
          <label v-for="(label, key) in sizes" :key="key">{{ label }}
            <input type="text" :value="current[key] ?? ''" :placeholder="String(resolved[key] ?? 'Например, 320 или 100%')" @change="updateSize(key, $event.target.value)" />
          </label>
        </div>
      </details>
      <details>
        <summary>Фон, граница и тень</summary>
        <div class="appearance-details">
          <div class="segments" aria-label="Готовые варианты оформления">
            <button class="editor-button editor-button--compact" v-for="(preset, key) in STYLE_PRESETS" :key="key" type="button" @click="applyPreset(key)">{{ preset.label }}</button>
          </div>
          <ColorPicker label="Фон" :model-value="current.backgroundColor" :fallback="resolved.backgroundColor ?? '#ffffff'" @update:model-value="update('backgroundColor', $event)" />
          <button v-if="current.backgroundColor !== undefined" class="editor-button editor-button--compact reset-field" type="button" @click="update('backgroundColor', '')">Сбросить фон</button>
          <ColorPicker label="Цвет границы" :model-value="current.borderColor" :fallback="resolved.borderColor" @update:model-value="update('borderColor', $event)" />
          <button v-if="current.borderColor !== undefined" class="editor-button editor-button--compact reset-field" type="button" @click="update('borderColor', '')">Сбросить цвет границы</button>
          <div class="field-grid">
            <label>Толщина границы, px<input type="number" min="0" :value="current.borderWidth ?? ''" :placeholder="String(resolved.borderWidth ?? '—')" @change="update('borderWidth', $event.target.value, 'number')" /></label>
            <label>Скругление, px<input type="number" min="0" :value="current.borderRadius ?? ''" :placeholder="String(resolved.borderRadius ?? '—')" @change="update('borderRadius', $event.target.value, 'number')" /></label>
            <label>Граница<select :value="current.borderStyle ?? ''" @change="update('borderStyle', $event.target.value)"><option value="">По умолчанию</option><option value="none">Нет</option><option value="solid">Сплошная</option><option value="dashed">Штриховая</option><option value="dotted">Точечная</option></select></label>
            <label>Тень<select :value="current.shadow ?? ''" @change="update('shadow', $event.target.value)"><option value="">По умолчанию</option><option value="none">Нет</option><option value="soft">Мягкая</option><option value="strong">Выраженная</option></select></label>
          </div>
        </div>
      </details>
    <InfoTilesStyleSettings v-if="blockType === 'infoTiles' && target === 'base'" :settings="settings"
      @update-setting="(key, value) => emit('update-setting', key, value)" @reset-grid="resetTileGrid" />
    <p v-else-if="blockType === 'infoTiles'" class="hint">Сетка, размер и цвета карточек находятся в базовом стиле.</p>
    <button class="editor-button editor-button--compact" type="button" @click="reset">{{ target !== 'base' ? 'Сбросить переопределения' : blockType === 'infoTiles' ? 'Сбросить базовый стиль секции' : 'Сбросить базовое оформление' }}</button>
  </section>
</template>

<style scoped>
.appearance, .appearance-details { display: grid; gap: 10px; min-width: 0; }
.appearance-details { margin-top: 8px; }
label { display: grid; gap: 5px; font-size: 12px; min-width: 0; }
input, select { box-sizing: border-box; width: 100%; min-width: 0; padding: 7px; border: 1px solid #dbe0e8; border-radius: 6px; background: white; }
.field-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
details { min-width: 0; border: 1px solid #dbe0e8; border-radius: 8px; padding: 8px; }
summary { cursor: pointer; font-size: 13px; font-weight: 600; }
.hint { margin: 0; color: #626b76; font-size: 11px; }
.segments { display: flex; flex-wrap: wrap; gap: 5px; margin: 8px 0; }
.reset-field { justify-self: start; }
:focus-visible { outline: 2px solid #17679b; outline-offset: 2px; }
</style>

