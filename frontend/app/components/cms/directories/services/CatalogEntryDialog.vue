<script setup>
import NsiServicePicker from '../nsi/NsiServicePicker.vue'
import { apiRequest } from '../../../../api/index.js'
import { createUuid } from '../../../../shared/cryptoCompat.js'

const props=defineProps({state:Object,editor:Object})
const emit=defineEmits(['close','saved'])
const path='/cms/service-catalog/'
const dialog=ref(null),busy=ref(false),error=ref('')
const {row={},mode}=props.editor
const sourceEdit=mode==='source'
const entry=mode==='edit'
const record=ref(row.record||null)
const link=ref(mode==='nsi'||!!row.record)
const title=ref(row.title||''),price=ref(String(row.price??'')),note=ref(row.note||'')
const code=ref(row.record?'':row.code||''),target=ref(row.target||''),verified=ref(false)
const source=ref(props.editor.source||props.state.sources.find(s=>s.status==='review')?.id||'')
const chosenSource=computed(()=>props.state.sources.find(s=>s.id===source.value))
const picked=ref(mode==='price'?row.id:null)
const q=ref(''),page=ref(null),offset=ref(0)
const fromPrice=computed(()=>!!row.origin||!!picked.value)
const priceList=computed(()=>mode==='price'&&!picked.value)
function chooseNsi(v){
  record.value=v
  if(v&&(fromPrice.value||!title.value.trim()))title.value=v.name
}
async function load(start=0){
  page.value=null
  if(!source.value)return
  busy.value=true;error.value=''
  try{
    const params=new URLSearchParams({view:'prices',source:source.value,q:q.value,offset:start})
    page.value=await apiRequest(path+'?'+params)
    offset.value=start
  }catch(e){error.value=e.message}finally{busy.value=false}
}
function select(item){
  picked.value=item.id
  title.value=item.title
  price.value=String(item.price??'')
  code.value=item.code
  link.value=!!item.code
  record.value=null
}
onMounted(()=>{
  dialog.value.showModal()
  if(priceList.value)load()
  else if(mode==='price')select(row)
})
onBeforeUnmount(()=>dialog.value?.close())
async function save(){
  if(priceList.value||busy.value)return
  error.value=''
  if(!sourceEdit&&link.value&&!record.value){error.value='Выберите запись НСИ или укажите, что услуга локальная.';return}
  if(!title.value.trim()){error.value='Введите название услуги.';return}
  busy.value=true
  try{
    const url=sourceEdit?'/cms/price-workspace/import-rows/'+row.id+'/review/':path
    const data=sourceEdit?{
      operation_id:createUuid(),expected_revision:chosenSource.value.revision,row_revision:row.row_revision,
      action:'verify',verified:verified.value,title:title.value,code:code.value,unit:row.unit||'',amount:price.value.trim().replace(',','.')
    }:{
      action:'save_entry',edition:props.state.edition,revision:props.state.revision,
      key:entry?row.id:null,origin:picked.value,source:source.value,source_revision:chosenSource.value?.revision,
      nsi:link.value?record.value.id:null,code:fromPrice.value?'':code.value,
      title:title.value,price:price.value,target:target.value,note:note.value
    }
    await apiRequest(url,{method:'POST',body:JSON.stringify(data)})
    emit('saved',sourceEdit)
  }catch(e){error.value=e.message}finally{busy.value=false}
}
</script>
<template>
  <dialog ref="dialog" class="entry-dialog" aria-labelledby="entry-heading" @cancel.prevent="!busy&&emit('close')">
    <header><h2 id="entry-heading">{{sourceEdit?'Исправить строку прейскуранта':entry?'Изменить услугу':'Добавить услугу'}}</h2>
      <button type="button" class="editor-button" :disabled="busy" @click="emit('close')">Закрыть</button></header>
    <p v-if="error" role="alert">{{error}}</p>
    <fieldset :disabled="busy">
      <template v-if="priceList">
        <label>Прейскурант<select v-model="source" @change="load()">
          <option value="">Выберите файл</option>
          <option v-for="s in state.sources" :key="s.id" :value="s.id">{{s.name}} · {{new Date(s.date).toLocaleString('ru')}}</option>
        </select></label>
        <form @submit.prevent="load()"><input v-model="q" type="search" maxlength="200" placeholder="Код или название"><button class="editor-button">Найти</button></form>
        <template v-if="page">
          <div class="pager"><button class="editor-button" :disabled="!offset" @click="load(offset-50)">Назад</button>
            Найдено {{page.count}}<button class="editor-button" :disabled="offset+50>=page.count" @click="load(offset+50)">Далее</button></div>
          <div class="options">
            <button type="button" v-for="item in page.items" :key="item.id" class="editor-button" :disabled="item.excluded||item.in_catalog" @click="select(item)">
              {{item.code||'Без кода'}} · {{item.title}} · {{item.price??'—'}} ₽
              {{item.excluded?' · Исключена':item.in_catalog?' · Уже в результатах формирования':''}}
            </button>
          </div>
        </template>
      </template>
      <template v-else>
        <div v-if="fromPrice" class="source-info">
          Код прейскуранта · {{entry?row.source_code||'без кода':code||'без кода'}}
          <p v-if="row.original_title">{{row.original_title}} · {{row.original_price??'—'}} ₽</p>
          <button v-if="mode==='price'" class="editor-button" @click="picked=null;load()">Другая строка</button>
        </div>
        <template v-if="!sourceEdit">
          <label>Связь с НСИ<select v-model="link">
            <option :value="false">{{fromPrice?'Локальная услуга без нормативного кода':'Без привязки к НСИ'}}</option>
            <option :value="true">Выбрать услугу из НСИ</option>
          </select></label>
          <NsiServicePicker v-if="link" :model-value="record" @update:model-value="chooseNsi"/>
          <p v-if="link&&record">В справочнике будет указан код {{record.code}}. Наименование можно изменить.</p>
        </template>
        <label v-if="sourceEdit||(!fromPrice&&!link)">{{sourceEdit?'Код по документу':'Собственный код'}} (необязательно)<input v-model="code" maxlength="100"></label>
        <label>Наименование услуги<textarea v-model="title" rows="3" required maxlength="500"></textarea></label>
        <label>Стоимость, ₽ {{sourceEdit?'':'(необязательно)'}}<input v-model="price" inputmode="decimal" maxlength="32"></label>
        <template v-if="!sourceEdit">
          <label>Категория и группа<select v-model="target">
            <option value="">Распределить позднее</option>
            <optgroup v-for="c in state.tree" :key="c.id" :label="c.title">
              <option v-for="g in c.groups" :key="g.id" :value="g.id">{{c.title}} / {{g.title}}</option>
            </optgroup>
          </select></label>
          <label>Комментарий для сотрудников<input v-model="note" maxlength="500"></label>
          <p>Изменения попадут в черновик справочника и сохранятся при повторном сравнении. Источники и публикация не изменятся.</p>
        </template>
        <template v-else>
          <p>Исправление относится к прейскуранту. Чтобы обновить справочник, повторите сравнение.</p>
          <label class="inline"><input type="checkbox" v-model="verified">Сверено с исходным документом</label>
        </template>
        <button type="button" class="editor-button editor-button--primary" :disabled="sourceEdit&&(!verified||!price)" @click="save">
          {{sourceEdit?'Сохранить строку':entry?'Сохранить в справочнике':'Добавить в справочник'}}
        </button>
      </template>
    </fieldset>
  </dialog>
</template>
<style scoped>
.entry-dialog{margin:auto;box-sizing:border-box;width:min(620px,96vw);max-height:92dvh;overflow:auto;padding:20px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-lg);background:var(--editor-surface);color:var(--editor-ink);box-shadow:var(--editor-shadow-menu)}
.entry-dialog::backdrop{background:rgb(37 45 55 / 45%)}
fieldset,.options,label{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;min-width:0}
fieldset{gap:16px;border:0;padding:0;margin:16px 0 0}
header,form,.pager,.inline{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
header,.pager{justify-content:space-between}
input[type=search]{flex:1}
.options{max-height:44vh;overflow:auto}
.options button{text-align:left;justify-content:flex-start}
p{margin:0;color:var(--editor-ink-soft)}
[role=alert]{color:var(--editor-danger);margin-top:12px}
.source-info{background:var(--editor-canvas);padding:12px;border-radius:var(--editor-radius-md)}
</style>
