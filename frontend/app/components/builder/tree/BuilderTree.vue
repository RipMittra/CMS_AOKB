<script setup>
import BuilderTreeNode from './BuilderTreeNode.vue'
import InsertBlockZone from './InsertBlockZone.vue'
defineProps({ blocks: { type: Array, default: () => [] }, selectedId: [String, Number], depth: { type: Number, default: 0 }, parentId: { default: null }, disabled: Boolean, bulkMode: Boolean, bulkIds: Array, eligibleIds: Array })
const emit = defineEmits(['select','move','duplicate','visibility','lock','remove','bulk-toggle'])
</script>
<template>
  <div class="blocks-list">
    <p v-if="!blocks.length" class="tree-empty-state">{{ depth ? 'Пока нет вложенных блоков.' : 'Страница пока пустая.' }}</p>
    <InsertBlockZone v-if="!bulkMode" :parent-id="parentId" :index="0" :depth="depth" :siblings="blocks" :disabled="disabled" />
    <template v-for="(block,index) in blocks" :key="block.id">
      <BuilderTreeNode :block="block" :index="index" :siblings="blocks" :selected-id="selectedId" :bulk-mode="bulkMode" :bulk-ids="bulkIds" :eligible-ids="eligibleIds" @bulk-toggle="emit('bulk-toggle',$event)" :depth="depth" :disabled="disabled" @select="emit('select',$event)" @move="(id,dir) => emit('move',id,dir)" @duplicate="emit('duplicate',$event)" @visibility="emit('visibility',$event)" @lock="emit('lock',$event)" @remove="emit('remove',$event)" />
      <InsertBlockZone v-if="!bulkMode" :parent-id="parentId" :index="index + 1" :depth="depth" :siblings="blocks" :disabled="disabled" />
    </template>
  </div>
</template>


<style scoped>
.blocks-list {
  display: flex;
  flex-direction: column;

  min-width: 0;
  gap: 0;
}

.tree-empty-state {
  margin: 4px 0;
  padding: 4px 6px;

  color: var(--editor-ink-soft);
  font-size: 11px;
  line-height: 1.4;

  overflow-wrap: break-word;
}

/* Компактные зоны вставки только внутри дерева */

@media (hover: hover) and (pointer: fine) {
  .blocks-list > :deep(
    .insert-zone:not(.is-prominent):not(.is-open)
  ) {
    min-height: 6px;
  }
}
</style>