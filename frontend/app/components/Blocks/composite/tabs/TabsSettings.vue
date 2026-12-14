<script setup>
import { inject } from 'vue'
defineProps({ block: { type: Object, required: true }, settings: { type: Object, required: true } })
defineEmits(['update-setting', 'replace-settings'])
const builderCommands = inject('builderCommands', null)
</script>
<template>
  <p>Каждая вкладка содержит собственные блоки. После добавления укажите её название в открывшихся настройках.</p>
  <ol><li v-for="(panel,index) in block.children ?? []" :key="panel.id">
    {{ panel.settings?.title || `Вкладка ${index + 1} — укажите название` }}{{ panel.hidden ? ' (скрыта)' : '' }}
    <span v-if="!panel.children?.some(child=>!child.hidden)"> — нет видимого содержимого</span>
    <button v-if="builderCommands" type="button" class="editor-button editor-button--compact" :disabled="index===0" @click="builderCommands.move(panel.id,block.id,index-1)">Выше</button>
    <button v-if="builderCommands" type="button" class="editor-button editor-button--compact" :disabled="index===(block.children.length-1)" @click="builderCommands.move(panel.id,block.id,index+1)">Ниже</button>
  </li></ol>
  <button v-if="builderCommands" type="button" class="editor-button" @click="builderCommands.insert('section',block.id)">Добавить вкладку</button>
</template>
