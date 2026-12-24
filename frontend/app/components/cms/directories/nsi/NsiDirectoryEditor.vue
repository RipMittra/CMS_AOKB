<script setup>
import {computed,ref} from 'vue'
const props=defineProps({versions:Array,selected:[String,Number],admin:Boolean})
const emit=defineEmits(['select','upload','next'])
const file=ref(null),number=ref('')
const current=computed(()=>props.versions.find(v=>v.id===props.selected))
function choose(event){
  file.value=event.target.files[0]||null
  const match=file.value?.name.match(/^1\.2\.643\.5\.1\.13\.13\.11\.1070_(\d+(?:\.\d+)*)(?:_csv)?\.(?:csv|zip)$/i)
  number.value=match?.[1]||''
}
function upload(){
  if(!file.value||!number.value.trim())return
  const body=new FormData()
  body.append('file',file.value)
  body.append('version',number.value.trim())
  body.append('oid','1.2.643.5.1.13.13.11.1070')
  emit('upload',body)
}
const date=value=>new Date(value).toLocaleString('ru-RU',{dateStyle:'short',timeStyle:'short'})
</script>
<template>
  <div class="nsi">
    <h2>Номенклатура медицинских услуг</h2>
    <p>Выберите редакцию для просмотра и сравнения с прейскурантом. Загрузка файла не меняет справочник сайта и опубликованные услуги.</p>
    <details v-if="admin" :open="!versions.length">
      <summary>Загрузить редакцию НСИ</summary>
      <form @submit.prevent="upload">
        <label>CSV или ZIP до 10 МиБ<input required type="file" accept=".csv,.zip" @change="choose"></label>
        <label>Номер редакции<input required v-model="number" maxlength="64" placeholder="Например, 2.10"></label>
        <button class="editor-button editor-button--primary" :disabled="!file||!number.trim()">Загрузить</button>
      </form>
      <small>Для файла со стандартным названием номер подставляется автоматически. Для других файлов укажите его по источнику.</small>
    </details>
    <p v-else-if="!versions.length">Загрузить редакцию может администратор.</p>
    <div v-if="current" class="selection">
      <label>Редакция НСИ<select :value="selected" @change="emit('select',Number($event.target.value))">
        <option v-for="v in versions" :key="v.id" :value="v.id">{{v.version}} · {{date(v.imported_at)}}</option>
      </select></label>
      <span>Записей в редакции <strong>{{current.total.toLocaleString('ru-RU')}}</strong></span>
      <button class="editor-button" type="button" @click="emit('next')">К прейскуранту →</button>
    </div>
    <details v-if="versions.length"><summary>История загрузок · {{versions.length}}</summary>
      <div class="entry" v-for="v in versions" :key="v.id">
        <strong>{{v.version}}</strong><span>{{date(v.imported_at)}}</span><span>{{v.total}} записей</span>
        <button type="button" :disabled="selected===v.id" @click="emit('select',v.id)">{{selected===v.id?'Открыта':'Посмотреть'}}</button>
      </div>
    </details>
  </div>
</template>
<style scoped>
.nsi{display:grid;gap:14px;min-width:0}h2,p{margin:0}p,small{line-height:1.55;color:var(--editor-ink-soft)}
summary{cursor:pointer;font-weight:600;padding:8px 0}
form,.selection,.entry{display:flex;align-items:end;gap:14px;flex-wrap:wrap;padding:12px 0}
.entry,.selection{align-items:center}.entry{border-bottom:1px solid var(--editor-border)}
.selection{background:var(--editor-selected,#eef6f5);padding:16px;border-radius:10px}
label{display:grid;gap:5px;font-size:14px;min-width:0}.selection button,.entry button{margin-left:auto}
</style>
