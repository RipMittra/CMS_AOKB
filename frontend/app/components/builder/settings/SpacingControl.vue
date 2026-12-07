<script setup>
const props = defineProps({ kind: String, current: Object, resolved: Object })
const emit = defineEmits(['change'])
const sides = [
  ['Top', 'Сверху'], ['Right', 'Справа'], ['Bottom', 'Снизу'], ['Left', 'Слева'],
]
const keyFor = side => props.kind + side
const effective = side => props.resolved[keyFor(side)] ?? (props.kind === 'padding' ? props.resolved.padding : undefined)

function updateAll(value) {
  const keys = sides.map(([side]) => keyFor(side))
  if (value === '' && props.kind === 'padding') keys.push('padding')
  emit('change', keys, value)
}
</script>

<template>
  <fieldset class="spacing">
    <legend>{{ kind === 'margin' ? 'Снаружи блока' : 'Внутри блока' }}</legend>
    <div class="spacing-grid">
      <label v-for="[side, label] in sides" :key="side" class="spacing-side">
        {{ label }}
        <input type="number" min="0" step="1" :value="current[keyFor(side)] ?? ''"
          :placeholder="String(effective(side) ?? '—')"
          @change="emit('change', [keyFor(side)], $event.target.value)" />
      </label>
    </div>
    <div class="spacing-actions" role="group" aria-label="Отступ со всех сторон">
      <span>Все стороны, px</span>
      <button class="editor-button editor-button--compact" v-for="value in [0, 8, 16, 24, 32]" :key="value" type="button" @click="updateAll(value)">{{ value }}</button>
      <button class="editor-button editor-button--compact" type="button" @click="updateAll('')">Сбросить</button>
    </div>
  </fieldset>
</template>

<style scoped>
.spacing { min-width: 0; margin-top: 10px; padding: 8px; border: 1px solid #dbe0e8; border-radius: 6px; }
legend { padding: 0 4px; font-size: 12px; }
.spacing-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 85px), 1fr)); gap: 8px; }
.spacing-grid .spacing-side { display: grid; min-width: 0; gap: 3px; font-size: 12px; }
input { box-sizing: border-box; width: 100%; min-width: 0; padding: 5px; }
.spacing-actions { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; margin-top: 9px; font-size: 11px; }
</style>
