<script setup>
import { computed, inject, ref } from 'vue'
import { catalogLabels } from '../../../shared/blocks/catalogEditor.js'
import { getBlockMetadata } from '../../../shared/blocks/palette.js'
import DirectoryBinding from './DirectoryBinding.vue'
import CatalogRecordList from './CatalogRecordList.vue'
const props = defineProps({block:{type:Object,required:true}})
const emit = defineEmits(['update-setting', 'replace-settings'])
const editor = inject('catalogEditor')
const context = computed(() => editor?.context.value)
const labels = computed(() => catalogLabels(context.value?.catalog))
const isCenters = computed(() => labels.value.entry === 'центр')
const isCatalog = computed(() => props.block.type === 'catalog')
const isEntry = computed(() => props.block.type === 'catalogEntry')
const hoursKey = computed(() => props.block.settings.pageHours && !props.block.settings.unitHours ? 'pageHours' : 'unitHours')
const tab = computed(() => editor?.view.value?.entry === props.block.id && editor.view.value.tab === 'items' ? 'items' : 'description')
const records = computed(() => (props.block.children ?? []).filter(row => row.type === (isCatalog.value ? 'catalogEntry' : 'catalogDetail')))
const content = computed(() => (props.block.children ?? []).filter(row => row.type !== 'catalogDetail'))
const contentTypes = computed(() => (editor?.allowed(props.block.id) ?? []).filter(type => !['catalogEntry','catalogDetail'].includes(type)))
const newType = ref('text')
const nameLabel = computed(() => isCatalog.value ? 'Название раздела' : isEntry.value ? (isCenters.value ? 'Название центра' : labels.value.entry === 'подразделение' ? 'Название подразделения' : 'Название записи') : (isCenters.value || labels.value.entry === 'подразделение' ? 'Название отделения' : 'Название вложенной записи'))
const labelOf = row => row.settings?.title || row.settings?.text || row.name || getBlockMetadata(row.type)?.title || 'Блок'
</script>

<template>
  <div class="catalog-settings">
    <p v-if="!editor" class="settings-description">Откройте каталог в редакторе страницы.</p>
    <template v-else>
      <p class="settings-description">Редактируется: {{ block.settings?.title || block.name }}. Изменения относятся к черновику этой страницы и появятся на сайте после её отдельной публикации. Общий справочник не изменяется.</p>
      <div class="catalog-actions">
        <button v-if="!isCatalog" type="button" class="editor-button editor-button--compact" @click="editor.open(context.catalog.id)">{{ labels.entries }}</button>
        <button v-if="!isCatalog && !isEntry && context.entry" type="button" class="editor-button editor-button--compact" @click="editor.open(context.entry.id,'items')">{{ labels.details }}: {{ context.entry.settings?.title }}</button>
      </div>
      <label :for="`record-title-${block.id}`">{{ nameLabel }}</label>
      <input :id="`record-title-${block.id}`" :value="block.settings?.title || ''" maxlength="300" @input="emit('update-setting','title',$event.target.value)" />
      <DirectoryBinding v-if="isCenters || block.settings?.directoryId" :key="`${editor.scope.value}-${block.id}`" :block="block" />
      <template v-if="isCatalog">
        <label><input type="checkbox" :checked="block.settings?.searchable !== false" @change="emit('update-setting','searchable',$event.target.checked)" /> Поиск в боковом меню</label>
        <template v-if="!isCenters">
          <label>Название вкладки описания<input :value="block.settings?.descriptionLabel || ''" maxlength="300" @input="emit('update-setting','descriptionLabel',$event.target.value)" /></label>
          <label>Название вкладки вложенных записей<input :value="block.settings?.collectionLabel || ''" maxlength="300" @input="emit('update-setting','collectionLabel',$event.target.value)" /></label>
        </template>
        <h3>{{ labels.entries }}</h3>
        <button type="button" class="editor-button editor-button--primary" @click="editor.insert('catalogEntry',block.id)">{{ labels.addEntry }}</button>
        <CatalogRecordList :records="records" :noun="labels.entry" :centers="isCenters" />
      </template>
      <template v-else>
        <aside class="settings-description">
          <strong>{{ isEntry ? 'Образец содержания центра или подразделения' : 'Образец содержания отделения' }}</strong>
          <p v-if="isEntry">Краткое описание → направления работы → сведения для обращения → контакты → документы → отделения.</p>
          <p v-else>Основные сведения → направления работы → подтверждённый режим работы → сведения для обращения → контакты → сотрудники.</p>
          <p>Заполняйте части существующими блоками ниже. Незаполненные разделы добавлять не требуется. Для сотрудников используйте выбор конкретных работников в блоке «Сотрудники» после приёмки общего справочника.</p>
        </aside>
        <label>Краткое описание<input :value="block.settings.unitSummary || ''" maxlength="1000" @input="emit('update-setting','unitSummary',$event.target.value)" /></label>
        <label v-if="isCenters && block.settings.unitSummary"><input type="checkbox" :checked="block.settings.hideUnitSummary !== true" @change="emit('update-setting','hideUnitSummary',!$event.target.checked)" /> Показывать краткое описание на этой странице</label>
        <label v-if="isCenters">Режим работы
          <textarea rows="3" :value="block.settings[hoursKey] || ''" maxlength="500" @input="emit('update-setting',hoursKey,$event.target.value)"></textarea>
          <span v-if="block.settings.directoryId && hoursKey === 'unitHours'">График связан со справочником. Перед публикацией сверьте часы с записью подразделения.</span>
          <span v-if="hoursKey === 'pageHours'">В справочнике график не указан. Эти часы появятся только на этой странице после публикации.</span>
        </label>
        <label v-else-if="!isEntry">Режим работы<input :value="block.settings.unitHours || ''" maxlength="500" @input="emit('update-setting','unitHours',$event.target.value)" /></label>
        <div v-if="isEntry" class="catalog-tabs" role="group" aria-label="Содержимое записи">
          <button type="button" class="editor-button" :aria-pressed="tab === 'description'" @click="editor.open(block.id,'description')">Описание</button>
          <button type="button" class="editor-button" :aria-pressed="tab === 'items'" @click="editor.open(block.id,'items')">{{ labels.details }}</button>
        </div>
        <template v-if="isEntry && tab === 'items'">
          <p class="settings-description">{{ isCenters ? 'Отделения этого центра. Их порядок определяет список на сайте.' : 'Вложенные записи выбранной категории.' }}</p>
          <button type="button" class="editor-button editor-button--primary" @click="editor.insert('catalogDetail',block.id)">{{ labels.addDetail }}</button>
          <DirectoryBinding v-if="isCenters || block.settings?.directoryId" :key="`${editor.scope.value}-${block.id}-departments`" :block="block" department-picker />
          <CatalogRecordList :records="records" :noun="labels.detail" :centers="isCenters" />
        </template>
        <template v-else>
          <h3>{{ isEntry ? 'Содержимое описания' : isCenters ? 'Содержимое отделения' : 'Содержимое записи' }}</h3>
          <p v-if="!content.length" class="settings-description">Добавьте первый блок содержимого.</p>
          <button v-for="row in content" :key="row.id" type="button" class="editor-button content-row" @click="editor.open(row.id)">{{ labelOf(row) }}{{ row.hidden ? ' (скрыто)' : '' }}</button>
          <label :for="`content-type-${block.id}`">Добавить блок</label>
          <select :id="`content-type-${block.id}`" v-model="newType"><option v-for="type in contentTypes" :key="type" :value="type">{{ getBlockMetadata(type)?.title || type }}</option></select>
          <button type="button" class="editor-button editor-button--primary" :disabled="!contentTypes.includes(newType)" @click="editor.insert(newType,block.id)">Добавить блок содержимого</button>
        </template>
      </template>
    </template>
  </div>
</template>

<style scoped>
.catalog-settings { display:grid; gap:10px; min-width:0; }
.catalog-actions,.catalog-tabs { display:flex; gap:6px; flex-wrap:wrap; }
.catalog-tabs button[aria-pressed=true] { border-color:var(--editor-accent); background:var(--editor-selected); }
label,h3 { font-size:13px; font-weight:600; }
input:not([type=checkbox]),select,textarea { box-sizing:border-box; width:100%; min-width:0; padding:8px; border:1px solid var(--editor-border); border-radius:var(--editor-radius-sm); font:inherit; background:var(--editor-surface); }
.content-row { justify-content:flex-start; text-align:left; overflow-wrap:anywhere; }
</style>
