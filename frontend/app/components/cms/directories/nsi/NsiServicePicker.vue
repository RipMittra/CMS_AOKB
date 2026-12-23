<script setup>
import { onMounted } from 'vue'
import { useNsiSearch } from './useNsiSearch.js'
const props = defineProps({ modelValue: { type: Object, default: null }, disabled: Boolean })
const emit = defineEmits(['update:modelValue'])
const { q, items, offset, nextOffset, loading, error, load, version, pageSize } = useNsiSearch({ pageSize: 20 })
onMounted(() => load(0))
</script>
<template>
  <div class="nsi-picker">
    <div v-if="props.modelValue" class="selected">
      <div><strong>{{ props.modelValue.name }}</strong><br><small>{{ props.modelValue.code }} · ID НСИ {{ props.modelValue.external_id }}</small></div>
      <button type="button" :disabled="disabled" @click="emit('update:modelValue', null)">Изменить</button>
    </div>
    <template v-else>
      <label>Медицинская услуга<input v-model="q" :disabled="disabled" maxlength="200" placeholder="Название, код или ID НСИ"></label>
      <p v-if="loading" role="status">Поиск…</p>
      <p v-else-if="error" role="alert" class="cms-context-error">{{ error }}</p>
      <p v-else-if="!version">Справочник НСИ ещё не активирован.</p>
      <p v-else-if="!items.length">Ничего не найдено.</p>
      <div v-else class="results">
        <button v-for="row in items" :key="row.id" type="button" :disabled="disabled" @click="emit('update:modelValue', row)">
          <strong>{{ row.name }}</strong><small>{{ row.code }} · ID {{ row.external_id }}</small>
        </button>
      </div>
      <div class="pager">
        <button type="button" :disabled="disabled || loading || offset===0" @click="load(Math.max(0,offset-pageSize))">Назад</button>
        <button type="button" :disabled="disabled || loading || nextOffset===null" @click="load(nextOffset)">Далее</button>
      </div>
    </template>
  </div>
</template>
<style scoped>
.nsi-picker,.results,label {display:grid;gap:8px}.results{max-height:300px;overflow:auto}
button,input{font:inherit;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);padding:8px;background:var(--editor-surface);color:var(--editor-ink)}
button{cursor:pointer}button:disabled{opacity:.5;cursor:default}
.results button{text-align:left;display:grid;gap:3px}.selected,.pager{display:flex;gap:8px;align-items:center;justify-content:space-between}
</style>
