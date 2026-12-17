<script setup>
import { inject, ref } from 'vue'
const props = defineProps({records:{type:Array,default:()=>[]}, noun:String, centers:Boolean})
const editor = inject('catalogEditor')
const pendingRemoval = ref(null)
function remove(id) { editor.remove(id); pendingRemoval.value = null }
</script>

<template>
  <div class="catalog-records">
    <p v-if="!records.length" class="settings-description">Список пуст. Добавьте первую запись.</p>
    <article v-for="(row,index) in records" :key="row.id" class="catalog-record">
      <label :for="`catalog-name-${row.id}`">Название: {{ noun }}</label>
      <input :id="`catalog-name-${row.id}`" :value="row.settings?.title || ''" maxlength="300" :disabled="row.locked" @change="editor.rename(row.id,$event.target.value)" />
      <p v-if="row.hidden || row.locked" class="settings-description">{{ row.hidden ? 'Скрыто на сайте. ' : '' }}{{ row.locked ? 'Редактирование заблокировано.' : '' }}</p>
      <p v-if="row.settings?.directoryId" class="settings-description">Связано с общим справочником. Дублирование создаёт самостоятельную копию страницы.</p>
      <div class="catalog-actions">
        <button type="button" class="editor-button editor-button--compact" @click="editor.open(row.id)">Изменить</button>
        <button v-if="row.type === 'catalogEntry'" type="button" class="editor-button editor-button--compact" @click="editor.open(row.id,'items')">{{ centers ? 'Отделения' : 'Вложенные записи' }}</button>
        <button type="button" class="editor-button editor-button--compact" :disabled="row.locked || index === 0 || records[index-1]?.locked" :aria-label="`Переместить выше: ${row.settings?.title || noun}`" @click="editor.reorder(row.id,-1)">Выше</button>
        <button type="button" class="editor-button editor-button--compact" :disabled="row.locked || index === records.length-1 || records[index+1]?.locked" :aria-label="`Переместить ниже: ${row.settings?.title || noun}`" @click="editor.reorder(row.id,1)">Ниже</button>
        <button type="button" class="editor-button editor-button--compact" :disabled="row.locked" @click="editor.duplicate(row.id)">Дублировать</button>
        <button type="button" class="editor-button editor-button--compact editor-button--danger" :disabled="row.locked" @click="pendingRemoval = row.id">Удалить из черновика</button>
      </div>
      <div v-if="pendingRemoval === row.id" class="catalog-confirm" role="group" aria-label="Подтверждение удаления">
        <p>Удалить «{{ row.settings?.title || noun }}» вместе с содержимым? Действие можно отменить.</p>
        <p v-if="row.settings?.directoryId">Запись будет убрана только из этой страницы. Справочник БД не изменится.</p>
        <button type="button" class="editor-button editor-button--compact editor-button--danger" :disabled="row.locked" @click="remove(row.id)">Удалить вместе с содержимым</button>
        <button type="button" class="editor-button editor-button--compact" @click="pendingRemoval = null">Отмена</button>
      </div>
    </article>
  </div>
</template>

<style scoped>
.catalog-records { display:grid; gap:12px; }
.catalog-record { display:grid; gap:8px; padding:12px; border:1px solid var(--editor-border); border-radius:var(--editor-radius-md); background:var(--editor-surface); min-width:0; }
label { font-size:13px; font-weight:600; }
input { box-sizing:border-box; width:100%; min-width:0; border:1px solid var(--editor-border); border-radius:var(--editor-radius-sm); padding:8px; font:inherit; background:var(--editor-surface); }
.catalog-actions { display:flex; flex-wrap:wrap; gap:4px; }
.catalog-confirm { padding:8px; border:1px solid var(--editor-border); border-radius:6px; background:var(--editor-canvas); font-size:13px; }
.catalog-confirm p { margin:0 0 8px; overflow-wrap:anywhere; }
</style>
