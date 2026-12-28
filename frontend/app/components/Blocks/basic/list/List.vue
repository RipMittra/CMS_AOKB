<script setup>
import { ref, computed, useId } from 'vue'
import { filterListItems } from '../../../../shared/blocks/utility.js'
import DepartmentTree from './DepartmentTree.vue'
const props = defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})
const query = ref(''), searchId = useId()
const visible = computed(() => filterListItems(props.settings.items, props.settings.searchable ? query.value : ''))
const hierarchy = computed(() => {
  if (query.value.trim() || props.settings.presentation !== 'directory-list' ||
      !visible.value.some(item => item.includes(' › '))) return null
  const roots = []
  const parents = []
  for (const path of visible.value) {
    const parts = path.split(' › ')
    const name = parts.pop()
    // Keep repeated department names under their own parent in source order.
    const parent = parents[parts.length - 1]
    const nested = parent && parent.path === parts.join(' › ')
    const node = { name: nested ? name : path, path, children: [] }
    ;(nested ? parent.children : roots).push(node)
    parents.length = parts.length
    parents.push(node)
  }
  return roots
})
</script>

<template>
  <section class="list-block">
    <h2 v-if="settings.title">{{ settings.title }}</h2>
    <div v-if="settings.searchable" class="list-search">
      <label :for="searchId">Поиск по списку</label>
      <input :id="searchId" v-model="query" type="search" placeholder="Введите название" />
      <p role="status">Найдено: {{ visible.length }} из {{ settings.items?.length || 0 }}</p>
      <button v-if="query" type="button" @click="query = ''">Сбросить поиск</button>
    </div>
    <p v-if="settings.searchable && !visible.length">Совпадений нет. Измените поисковый запрос.</p>
    <DepartmentTree v-if="hierarchy" :nodes="hierarchy" />
    <ol v-else-if="settings.listType === 'number'" class="custom-list">
      <li v-for="(item, index) in visible" :key="index">
        {{ item }}
      </li>
    </ol>
    <ul v-else class="custom-list">
      <li v-for="(item, index) in visible" :key="index">
        {{ item }}
      </li>
    </ul>
  </section>
</template>

<style scoped>
.list-search {display:grid;gap:8px;max-width:520px;margin-bottom:16px;font-size:14px}
.list-search input {width:100%;box-sizing:border-box;padding:10px 12px;border:1px solid #dbe0e8;border-radius:6px;color:inherit;background:white;font:inherit}
.list-search p {margin:0;color:#617382}.list-search button {justify-self:start;background:none;border:0;text-decoration:underline;color:inherit;font:inherit;cursor:pointer}
.list-search :is(input,button):focus-visible {outline:2px solid #17679b;outline-offset:3px}
h2 {
  margin: 0 0 10px;
  color: #173d59;
  font-size: 30px;
  font-weight: 400;
  line-height: 1.3;
}
.custom-list {
  margin: 0;
  padding-left: 28px;
  color: #627e93;
  list-style-position: outside;
}

ol.custom-list { list-style-type: decimal; }
ul.custom-list { list-style-type: disc; }
.custom-list li {
  margin-bottom: 8px;
  padding-left: 4px;
  overflow-wrap: anywhere;
}
</style>
