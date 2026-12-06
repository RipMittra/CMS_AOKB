<script setup>
const props = defineProps({ settings:{type:Object,required:true} })
const emit = defineEmits(['replace-settings'])
function edit(r,c,value){ const rows=props.settings.rows.map(row=>[...row]);rows[r][c]=value;emit('replace-settings',{...props.settings,rows}) }
function resize(axis,delta){ const rows=props.settings.rows.map(row=>[...row]);if(axis==='row'){if(delta>0 && rows.length<50)rows.push(Array(rows[0].length).fill(''));else if(delta<0 && rows.length>1)rows.pop()}else{for(const row of rows){if(delta>0 && row.length<12)row.push('');else if(delta<0 && row.length>1)row.pop()}}emit('replace-settings',{...props.settings,rows}) }
</script>
<template><div class="table-settings">
<label>Название таблицы<input :value="settings.caption" @input="emit('replace-settings',{...settings,caption:$event.target.value})" /></label>
<label><input type="checkbox" :checked="settings.header" @change="emit('replace-settings',{...settings,header:$event.target.checked})" />Первая строка — заголовки</label>
<p>{{ settings.rows.length }} строк × {{ settings.rows[0].length }} столбцов</p>
<div><button type="button" :disabled="settings.rows.length>=50" @click="resize('row',1)">+ Строка</button><button type="button" :disabled="settings.rows.length<=1" @click="resize('row',-1)">− Последняя строка</button><button type="button" :disabled="settings.rows[0].length>=12" @click="resize('column',1)">+ Столбец</button><button type="button" :disabled="settings.rows[0].length<=1" @click="resize('column',-1)">− Последний столбец</button></div>
<details v-for="(row,r) in settings.rows" :key="r" :open="r===0"><summary>Строка {{ r+1 }}</summary><label v-for="(cell,c) in row" :key="c">Столбец {{ c+1 }}<textarea :value="cell" maxlength="10000" @input="edit(r,c,$event.target.value)" /></label></details>
</div></template>
<style scoped>.table-settings{display:grid;gap:12px}label{display:block;margin:8px 0;font-size:12px}textarea,input:not([type=checkbox]){box-sizing:border-box;width:100%;padding:8px;border:1px solid #dbe0e8;border-radius:6px}button{margin:3px;padding:6px;cursor:pointer}details{border:1px solid #dbe0e8;padding:8px;border-radius:6px}summary{cursor:pointer}</style>
