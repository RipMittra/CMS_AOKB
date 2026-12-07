<script setup>
import { reactive, useId } from 'vue'
import CollectionItemActions from './CollectionItemActions.vue'

defineProps({
  title: { type: String, required: true },
  items: { type: Array, required: true },
  itemTitle: { type: Function, required: true },
  addLabel: { type: String, required: true },
  removeLabel: { type: String, required: true },
  emptyLabel: { type: String, default: 'Список пока пуст.' },
  minimum: { type: Number, default: 0 },
  openFirst: { type: Boolean, default: true },
  exclusive: Boolean,
})
const emit = defineEmits(['add', 'move', 'remove'])
const group = useId()
const expanded = reactive(new Map())
const keyFor = (item, index) => item.id ?? index
const isOpen = (item, index) => expanded.get(keyFor(item, index)) ?? false

</script>

<template>
  <section class="collection-editor">
    <h3 class="aokb-settings-group-title">{{ title }}</h3>
    <slot name="hint" />
    <p v-if="!items.length" class="collection-empty">{{ emptyLabel }}</p>
    <details
      v-for="(item, index) in items"
      :key="keyFor(item, index)"
      :name="exclusive ? group : undefined"
      class="aokb-item-group"
      :open="expanded.get(keyFor(item, index)) ?? (openFirst && index === 0)"
      @toggle.self="expanded.set(keyFor(item, index), $event.target.open)"
    >
      <summary class="aokb-item-summary">{{ itemTitle(item, index) }}</summary>
      <div class="aokb-item-body">
        <slot :item="item" :index="index" :open="isOpen(item, index)" />
        <CollectionItemActions
          :index="index"
          :count="items.length"
          :minimum="minimum"
          :remove-label="removeLabel"
          @move="emit('move', index, $event)"
          @remove="emit('remove', index)"
        />
      </div>
    </details>
    <button class="editor-button editor-button--compact collection-add" type="button" @click="emit('add')">
      <UIcon name="i-tabler-plus" mode="svg" aria-hidden="true" />
      {{ addLabel }}
    </button>
  </section>
</template>

<style scoped>
.collection-editor { display: grid; gap: var(--editor-space-2, 8px); min-width: 0; }
.collection-editor > h3 { margin-block: var(--editor-space-3, 12px) 0; }
.collection-empty { margin: 0; color: var(--editor-ink-soft); font-size: 12px; }
.collection-add { justify-self: start; }
</style>
