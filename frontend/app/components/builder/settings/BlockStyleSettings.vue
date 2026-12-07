<script setup>
import { ref, watch } from 'vue'
const props = defineProps({ block: { type: Object, default: null }, settings: { type: Object, default: () => ({}) } })
const emit = defineEmits(['update-setting', 'replace-settings'])
function updateSetting(key, value) { emit('update-setting', key, value) }
const sides = ['Top', 'Right', 'Bottom', 'Left']

function getSpacingValue(settings, type, side) {
  const key = `${type}${side}`

  if (settings[key] !== undefined) {
    return Number(settings[key])
  }

  if (type === 'padding') {
    return Number(settings.padding ?? 0)
  }

  return 0
}

function areSpacingEqual(type) {
  const currentSettings = props.block?.settings ?? {}
  const values = sides.map(side =>
    getSpacingValue(currentSettings, type, side),
  )

  return values.every(value => value === values[0])
}

const paddingLinked = ref(true)
const marginLinked = ref(true)

watch(
  () => props.block?.id,
  () => {
    paddingLinked.value = areSpacingEqual('padding')
    marginLinked.value = areSpacingEqual('margin')
  },
  { immediate: true },
)

function updateSpacing(type, side, value) {
  if (!props.block) return

  const numericValue = Number(value)
  const isLinked = type === 'padding'
    ? paddingLinked.value
    : marginLinked.value

  const nextSettings = { ...props.block.settings }

  if (isLinked) {
    sides.forEach(currentSide => {
      nextSettings[`${type}${currentSide}`] = numericValue
    })
  } else {
    nextSettings[`${type}${side}`] = numericValue
  }

  emit('replace-settings', nextSettings)
}

function toggleSpacingLinked(type, checked) {
  if (!props.block) return

  const currentSettings = props.block.settings ?? {}
  const nextSettings = { ...currentSettings }

  if (checked) {
    // При связывании берём значение верхней стороны
    const value = getSpacingValue(currentSettings, type, 'Top')

    sides.forEach(side => {
      nextSettings[`${type}${side}`] = value
    })
  }

  if (type === 'padding') {
    paddingLinked.value = checked
  } else {
    marginLinked.value = checked
  }

  emit('replace-settings', nextSettings)
}

function resetStyles() {
  if (!props.block) return

  const nextSettings = { ...(props.block.settings ?? {}) }

  const styleKeys = [
    'textColor',
    'backgroundColor',
    'fontSize',
    'padding',
    'paddingTop',
    'paddingRight',
    'paddingBottom',
    'paddingLeft',
    'marginTop',
    'marginRight',
    'marginBottom',
    'marginLeft',
    'borderRadius',
  ]

  styleKeys.forEach(key => {
    delete nextSettings[key]
  })

  paddingLinked.value = true
  marginLinked.value = true

  emit('replace-settings', nextSettings)
}



</script>
<template>
<details class="style-panel" open>
        <summary>Внешний вид</summary>

        <label for="style-text-color">Цвет текста</label>
        <div class="color-control">
          <input
            id="style-text-color"
            type="color"
            :value="settings.textColor ?? '#313B48'"
            @input="updateSetting('textColor', $event.target.value)"
          />
          <span>{{ settings.textColor ?? '#313B48' }}</span>
        </div>

        <label for="style-background">Цвет фона</label>
        <div class="color-control">
          <input
            id="style-background"
            type="color"
            :value="settings.backgroundColor ?? '#FFFFFF'"
            @input="updateSetting('backgroundColor', $event.target.value)"
          />
          <span>{{ settings.backgroundColor ?? '#FFFFFF' }}</span>
        </div>

        <label for="style-font-size">
          Размер шрифта: {{ settings.fontSize ?? 12 }} px
        </label>
        <input
          id="style-font-size"
          type="range"
          min="12"
          max="48"
          step="1"
          :value="settings.fontSize ?? 0"
          @input="updateSetting('fontSize', Number($event.target.value))"
        />


<!-- Внутренние отступы -->
<div class="spacing-group">
  <div class="spacing-heading">
    <strong>Внутренние отступы</strong>
    <label class="link-control">
      <input
        type="checkbox"
        :checked="paddingLinked"
        @change="toggleSpacingLinked('padding', $event.target.checked)"
      />
      Связать стороны
    </label>
  </div>

  <template v-if="paddingLinked">
    <label for="padding-all">
      Все стороны:
      {{ getSpacingValue(settings, 'padding', 'Top') }} px
    </label>
    <input
      id="padding-all"
      type="range"
      min="0"
      max="80"
      step="4"
      :value="getSpacingValue(settings, 'padding', 'Top')"
      @input="updateSpacing('padding', 'Top', $event.target.value)"
    />
  </template>

  <template v-else>
    <div class="spacing-control">
      <label for="padding-top">Сверху: {{ getSpacingValue(settings, 'padding', 'Top') }} px</label>
      <input id="padding-top" type="range" min="0" max="80" step="4"
        :value="getSpacingValue(settings, 'padding', 'Top')"
        @input="updateSpacing('padding', 'Top', $event.target.value)" />
    </div>

    <div class="spacing-control">
      <label for="padding-right">Справа: {{ getSpacingValue(settings, 'padding', 'Right') }} px</label>
      <input id="padding-right" type="range" min="0" max="80" step="4"
        :value="getSpacingValue(settings, 'padding', 'Right')"
        @input="updateSpacing('padding', 'Right', $event.target.value)" />
    </div>

    <div class="spacing-control">
      <label for="padding-bottom">Снизу: {{ getSpacingValue(settings, 'padding', 'Bottom') }} px</label>
      <input id="padding-bottom" type="range" min="0" max="80" step="4"
        :value="getSpacingValue(settings, 'padding', 'Bottom')"
        @input="updateSpacing('padding', 'Bottom', $event.target.value)" />
    </div>

    <div class="spacing-control">
      <label for="padding-left">Слева: {{ getSpacingValue(settings, 'padding', 'Left') }} px</label>
      <input id="padding-left" type="range" min="0" max="80" step="4"
        :value="getSpacingValue(settings, 'padding', 'Left')"
        @input="updateSpacing('padding', 'Left', $event.target.value)" />
    </div>
  </template>
</div>

<!-- Внешние отступы -->
<div class="spacing-group">
  <div class="spacing-heading">
    <strong>Внешние отступы</strong>
    <label class="link-control">
      <input
        type="checkbox"
        :checked="marginLinked"
        @change="toggleSpacingLinked('margin', $event.target.checked)"
      />
      Связать стороны
    </label>
  </div>

  <template v-if="marginLinked">
    <label for="margin-all">
      Все стороны:
      {{ getSpacingValue(settings, 'margin', 'Top') }} px
    </label>
    <input
      id="margin-all"
      type="range"
      min="0"
      max="80"
      step="4"
      :value="getSpacingValue(settings, 'margin', 'Top')"
      @input="updateSpacing('margin', 'Top', $event.target.value)"
    />
  </template>

  <template v-else>
    <div class="spacing-control">
      <label for="margin-top">Сверху: {{ getSpacingValue(settings, 'margin', 'Top') }} px</label>
      <input id="margin-top" type="range" min="0" max="80" step="4"
        :value="getSpacingValue(settings, 'margin', 'Top')"
        @input="updateSpacing('margin', 'Top', $event.target.value)" />
    </div>

    <div class="spacing-control">
      <label for="margin-right">Справа: {{ getSpacingValue(settings, 'margin', 'Right') }} px</label>
      <input id="margin-right" type="range" min="0" max="80" step="4"
        :value="getSpacingValue(settings, 'margin', 'Right')"
        @input="updateSpacing('margin', 'Right', $event.target.value)" />
    </div>

    <div class="spacing-control">
      <label for="margin-bottom">Снизу: {{ getSpacingValue(settings, 'margin', 'Bottom') }} px</label>
      <input id="margin-bottom" type="range" min="0" max="80" step="4"
        :value="getSpacingValue(settings, 'margin', 'Bottom')"
        @input="updateSpacing('margin', 'Bottom', $event.target.value)" />
    </div>

    <div class="spacing-control">
      <label for="margin-left">Слева: {{ getSpacingValue(settings, 'margin', 'Left') }} px</label>
      <input id="margin-left" type="range" min="0" max="80" step="4"
        :value="getSpacingValue(settings, 'margin', 'Left')"
        @input="updateSpacing('margin', 'Left', $event.target.value)" />
    </div>
  </template>
</div>

      <label for="style-radius">
        Скругление углов: {{ settings.borderRadius ?? 0 }} px
      </label>
      <input
        id="style-radius"
        type="range"
        min="0"
        max="32"
        step="2"
        :value="settings.borderRadius ?? 0"
        @input="updateSetting('borderRadius', Number($event.target.value))"
      />

      <button
        type="button"
        class="reset-styles"
        @click="resetStyles"
      >
      Сбросить стили
      </button>

        </details>
</template>
<style scoped>
label { color: var(--aokb-ink); font-size: 13px; font-weight: 600; }
input, textarea, select { box-sizing: border-box; width: 100%; min-width: 0; padding: 10px; border: 1px solid var(--aokb-control-border); border-radius: 6px; color: var(--aokb-ink); background: #fff; font: inherit; }
.style-panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 8px;
  padding: 14px;
  border: 1px solid #e1e4e9;
  border-radius: 8px;
  background: var(--aokb-soft);
}

.style-panel summary {
  margin-bottom: 4px;
  color: var(--aokb-ink);
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
}

.color-control {
  display: flex;
  align-items: center;
  gap: 10px;
}

.color-control input[type="color"] {
  width: 48px;
  height: 36px;
  padding: 3px;
  cursor: pointer;
}

.color-control span {
  color: #64748b;
  font-size: 12px;
}

.style-panel input[type="range"] {
  padding: 0;
  accent-color: #f36b0a;
  cursor: pointer;
}

.reset-styles {
  padding: 9px 12px;
  border: 1px solid #d5dce4;
  border-radius: 6px;
  background: #fff;
  color: var(--aokb-ink);
  font: inherit;
  font-size: 13px;
  cursor: pointer;
}

.reset-styles:hover {
  background: #f1f5f9;
}
.spacing-group {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px;
  border: 1px solid #e1e4e9;
  border-radius: 8px;
  background: #fff;
}

.spacing-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  color: var(--aokb-ink);
  font-size: 13px;
}

.link-control {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 400;
  cursor: pointer;
}

.link-control input {
  width: auto;
  accent-color: var(--aokb-ink);
}

.spacing-control {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.spacing-group input[type="range"] {
  padding: 0;
  accent-color: var(--aokb-ink);
  cursor: pointer;
}




</style>
