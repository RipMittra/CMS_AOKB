<script setup>
import {apiRequest} from '../../../../api/index.js'
const state=ref(null),busy=ref(false),error=ref(''),notice=ref('')
async function load(){busy.value=true;error.value='';try{state.value=await apiRequest('/cms/service-catalog/publish/')}catch(e){error.value=e.message}finally{busy.value=false}}
async function publish(){if(!state.value?.count||busy.value)return;busy.value=true;error.value='';notice.value='';try{const result=await apiRequest('/cms/service-catalog/publish/',{method:'POST',body:JSON.stringify({expected_revision:state.value.revision})});notice.value=`Опубликовано ${result.count} услуг; цены показаны у ${result.with_price} однозначно сопоставленных строк.`;await load()}catch(e){error.value=e.message}finally{busy.value=false}}
onMounted(load)
</script>
<template><section class="catalog-publisher">
  <h2>Полный список услуг</h2>
  <p>Публикуется текущий состав без изменения названий. Группы и категории берутся из списка. Цена показывается только при однозначном совпадении кода и названия с НСИ.</p>
  <p v-if="error" role="alert">{{error}}</p><p v-if="notice" role="status">{{notice}}</p>
  <template v-if="state"><div class="catalog-summary"><strong>{{state.count}} услуг</strong><span>{{state.groups.length}} групп</span><span v-if="state.published_revision===state.revision">Текущий список опубликован</span><span v-else-if="state.published_count">На сайте: {{state.published_count}} услуг из прежнего снимка</span></div>
    <details><summary>Посмотреть группы</summary><ul><li v-for="group in state.groups" :key="group.title">{{group.title}} — {{group.count}}</li></ul></details>
    <button type="button" :disabled="busy||!state.count||state.published_revision===state.revision" @click="publish"><UIcon name="i-tabler-world-upload" aria-hidden="true" /> Опубликовать полный список</button>
  </template>
</section></template>
<style scoped>.catalog-publisher{padding:16px 24px;display:grid;gap:12px;max-width:920px;color:var(--editor-ink)}h2,p{margin:0}p{color:var(--editor-ink-soft)}.catalog-summary{display:flex;flex-wrap:wrap;gap:8px 18px;padding:12px;border:1px solid var(--editor-border);border-radius:8px}details{border:1px solid var(--editor-border);border-radius:8px;padding:12px}summary{cursor:pointer}ul{margin:10px 0 0;padding-left:22px}button{justify-self:start;display:inline-flex;align-items:center;gap:8px;padding:9px 14px;border:1px solid var(--editor-accent);border-radius:6px;background:var(--editor-accent);color:var(--editor-ink);font:inherit;font-weight:600;cursor:pointer}button:disabled{opacity:.5;cursor:default}@media(max-width:700px){.catalog-publisher{padding:12px}}</style>
