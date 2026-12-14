<script setup>
import { computed, ref, nextTick, inject } from 'vue'
import './settingsDesignSystem.css'
import CatalogSettings from '../../Blocks/catalog/CatalogSettings.vue'
import InfoTilesSettings from '../../Blocks/visual/info-tiles/InfoTilesSettings.vue'
import TextSettings from '../../Blocks/basic/text/TextBlockSettings.vue'
import ImageSettings from '../../Blocks/basic/image/ImageSettings.vue'
import ListSettings from '../../Blocks/basic/list/ListSettings.vue'
import HeroSettings from '../../Blocks/visual/hero/HeroSettings.vue'
import SliderSettings from '../../Blocks/visual/slider/SliderSettings.vue'
import ServicesSettings from '../../Blocks/domain/services/ServicesSettings.vue'
import NewsSettings from '../../Blocks/domain/news/NewsSettings.vue'
import EmployeesSettings from '../../Blocks/employees/EmployeesSettings.vue'
import OrganizationsSettings from '../../Blocks/standalone/organizations/OrganizationsSettings.vue'
import AwardsSettings from '../../Blocks/standalone/awards/AwardsSettings.vue'
import InfPanelSettings from '../../Blocks/standalone/infpanel/InfPanelSettings.vue'
import DocumentSettings from '../../Blocks/documents/DocumentSettings.vue'
import TableSettings from '../../Blocks/basic/table/TableSettings.vue'
import ContactSettings from '../../Blocks/domain/contacts/ContactSettings.vue'
import ServiceCatalogSettings from '../../Blocks/domain/service-catalog/ServiceCatalogSettings.vue'
import RichTextEditor from '../../ui/RichTextEditor.vue'
import { resolveRichText } from '~/utils/sanitize'
import { LAYOUTS } from '../../../shared/blocks/layouts.js'
import LinkPicker from '../../ui/LinkPicker.vue'
import SettingsField from '../../ui/SettingsField.vue'
import CollectionItemActions from './CollectionItemActions.vue'
import { useSettingsCollection } from '../../../composables/useSettingsCollection.js'

const catalogEditor = inject('catalogEditor',null)
const builderCommands = inject('builderCommands',null)
const contentPanels = {
  documents: DocumentSettings,
  serviceCatalog:ServiceCatalogSettings,
  awards: AwardsSettings,
  contactDirectory: ContactSettings,
  contactMap: ContactSettings,
  employees: EmployeesSettings,
  hero: HeroSettings,
  image: ImageSettings,
  infoTiles: InfoTilesSettings,
  infpanel: InfPanelSettings,
  list: ListSettings,
  news: NewsSettings,
  organizations: OrganizationsSettings,
  services: ServicesSettings,
  slider: SliderSettings,
  table: TableSettings,
  text: TextSettings,
}

const contentFields = {
  heading: [
    { key: 'text', label: 'Текст заголовка', placeholder: 'Введите заголовок', maxLength: 1000 },
    { key: 'level', label: 'Уровень заголовка', defaultValue: 'h2', hint: 'Используйте H1 для главного заголовка страницы, H2 — для раздела, H3 и ниже — для вложенных подразделов. Не выбирайте уровень только ради размера текста.', options: [
      ['h1', 'H1 — главный заголовок страницы'],
      ['h2', 'H2 — заголовок раздела'],
      ['h3', 'H3 — подраздел'],
      ['h4', 'H4 — вложенный подраздел'],
      ['h5', 'H5 — глубокий уровень'],
      ['h6', 'H6 — глубокий уровень'],
    ] },
    { key: 'align', label: 'Выравнивание текста', defaultValue: 'left', hint: 'Применяется только к этому заголовку.', options: [
      ['left', 'По левому краю'],
      ['center', 'По центру'],
      ['right', 'По правому краю'],
    ] },
  ],
  button: [
    { key: 'text', label: 'Текст кнопки', placeholder: 'Подробнее' },
    { key: 'url', label: 'Ссылка', type: 'link' },
  ],
  section: [{ key: 'title', label: 'Название секции' }],
}

const props = defineProps({
  block: {
    type: Object,
    default: null,
  },
  documentBlocks: {
    type: Array,
    default: () => [],
  },
})

const emit = defineEmits(['update-block'])

const settings = computed(() => props.block?.settings ?? {})
function countEmbeddedH1(value) {
  if (Array.isArray(value)) return value.reduce((total, item) => total + countEmbeddedH1(item), 0)
  if (!value || typeof value !== 'object') return 0
  return Object.entries(value).reduce((total, [key, item]) => {
    if (/Html$/i.test(key) && typeof item === 'string') return total + (item.match(/<h1\b[^>]*>/gi)?.length ?? 0)
    if (item && typeof item === 'object') return total + countEmbeddedH1(item)
    return total
  }, 0)
}
const pageH1Count = computed(() => {
  let total = 0
  const visit = nodes => {
    for (const node of nodes ?? []) {
      if (node.hidden) continue
      if (node.type === 'heading' && (node.settings?.level ?? 'h2') === 'h1') total++
      total += countEmbeddedH1(node.settings)
      visit(node.children)
    }
  }
  visit(props.documentBlocks)
  return total
})
const contentPanel = ref(null)
const customPanel = ref(null)
const panelComponent = computed(() => Object.hasOwn(contentPanels, props.block?.type) ? contentPanels[props.block.type] : null)
const fields = computed(() => Object.hasOwn(contentFields, props.block?.type) ? contentFields[props.block.type] : null)
async function openContent(action) {
  await nextTick()
  if (action && customPanel.value?.focusField) customPanel.value.focusField(action)
  else contentPanel.value?.focus()
}
defineExpose({ openContent })

function replaceSettings(nextSettings) {
  if (!props.block) return
  emit('update-block', { ...props.block, settings: nextSettings })
}

function updateSetting(key, value, group) {
  if (!props.block) return

  emit('update-block', {
    ...props.block,
    settings: {
      ...props.block.settings,
      [key]: value,
    },
  }, group)
}

function suggestContactLabel(contact) {
  if(props.block?.type!=='button' || settings.value.text?.trim())return
  emit('update-block',{...props.block,settings:{...settings.value,url:contact.url,text:contact.label}})
}

const stats = useSettingsCollection(
  () => settings.value.items ?? [],
  items => updateSetting('items', items),
  () => ({
    id: `stat-${Date.now()}`,
    label: 'Новый показатель',
    value: 0,
    icon: 'patients',
    suffix: '',
  }),
)

function updateStat(index, key, value) {
  stats.update(index, key, key === 'value' ? Math.max(0, Number(value) || 0) : value)
}


</script>

<template>
  <section class="settings">
    <p v-if="!block" class="empty">
      Выберите блок в рабочей области, чтобы изменить его настройки.
    </p>

    <template v-else>
      <div class="settings-heading">
      <h2>{{ block.settings?.title || block.name }}</h2>
      <p class="settings-description">Оформление задано единым стилем сайта. Здесь редактируется содержимое.</p>
      </div>
      <button v-if="catalogEditor?.context.value.catalog && !['catalog','catalogEntry','catalogDetail'].includes(block.type)" type="button" class="editor-button editor-button--compact" @click="catalogEditor.open((catalogEditor.context.value.detail || catalogEditor.context.value.entry).id)">Вернуться к описанию</button>
      <div id="aokb-panel-content" ref="contentPanel" class="settings-tab-panel" role="region" aria-label="Содержимое блока" tabindex="0">

    <CatalogSettings v-if="['catalog','catalogEntry','catalogDetail'].includes(block.type)" :block="block" @update-setting="updateSetting" />
    <component v-else-if="panelComponent" :key="block.id" :is="panelComponent" ref="customPanel"
      :settings="settings"
        v-bind="panelComponent === ContactSettings ? { type: block.type, blockId:block.id } : {}"
      @update-setting="updateSetting" @replace-settings="replaceSettings"
    />
    <template v-else-if="fields">
      <template v-for="field in fields" :key="field.key">
        <LinkPicker v-if="field.type === 'link'" :label="field.label" :model-value="settings[field.key] ?? ''"
          @update:model-value="updateSetting(field.key, $event)" @select-contact="suggestContactLabel" />
        <SettingsField v-else :label="field.label" :hint="field.hint" :for="`block-setting-${field.key}`">
          <select v-if="field.options" :id="`block-setting-${field.key}`"
            :value="settings[field.key] ?? field.defaultValue" @change="updateSetting(field.key, $event.target.value)">
            <option v-for="[value, label] in field.options" :key="value" :value="value">{{ label }}</option>
          </select>
          <input v-else :id="`block-setting-${field.key}`" type="text" :value="settings[field.key] ?? ''"
            :placeholder="field.placeholder" :maxlength="field.maxLength" @input="updateSetting(field.key, $event.target.value)" />
        </SettingsField>
      </template>
      <template v-if="block.type === 'heading'">
        <p class="settings-description">Текст задаётся для этой страницы. Оформление определяется стилем сайта. Изменения появятся на сайте после публикации страницы.</p>
        <p v-if="!settings.text?.trim()" class="settings-description" role="status">Введите текст заголовка. Пустой заголовок не отображается на сайте.</p>
        <p v-if="pageH1Count === 0" class="settings-description" role="status">Среди блоков страницы не найден H1. Проверьте, есть ли главный заголовок в шаблоне страницы, прежде чем назначать его здесь.</p>
      </template>
      <p v-if="block.type === 'heading' && pageH1Count > 1" class="settings-description" role="status">
        На странице найдено несколько H1. Оставьте этот уровень только у главного заголовка, а разделам назначьте H2 или ниже.
      </p>
      <p v-if="block.type === 'section'">Добавляйте дочерние блоки через «+» в структуре. В секцию можно добавить вложенный блок «Вкладки».</p>
    </template>
    <p v-else-if="block.type === 'demoBanner'" class="settings-description">
      У демонстрационного баннера фиксированное содержимое. Для редактируемого содержимого используйте обычные блоки.
    </p>
    <p v-else-if="block.type === 'divider'">Разделитель не содержит текста. Оформление соответствует стилю сайта.</p>

        <template v-else-if="block.type === 'statistic'">
        <h3>Статистика достижений</h3>
        <p class="settings-description">
          Настройте числовые показатели, подписи и иконки.
        </p>

        <div
          v-for="(item, index) in settings.items ?? []"
          :key="item.id"
          class="stat-editor"
        >
          <div class="stat-editor-heading">
            <strong>Показатель {{ index + 1 }}</strong>

            <CollectionItemActions :index="index" :count="settings.items.length"
              @move="stats.move(index, $event)" @remove="stats.remove(index)" />
          </div>

          <label>
            Подпись
            <input
              :value="item.label"
              type="text"
              placeholder="Например, Пациенты"
              @input="updateStat(index, 'label', $event.target.value)"
            />
          </label>

          <label>
            Количество
            <input
              :value="item.value"
              type="number"
              min="0"
              step="1"
              @input="updateStat(index, 'value', $event.target.value)"
            />
          </label>

          <label>
            Иконка
            <select
              :value="item.icon"
              @change="updateStat(index, 'icon', $event.target.value)"
            >
              <option value="patients">Пациенты</option>
              <option value="operations">Операции</option>
              <option value="employees">Сотрудники</option>
              <option value="beds">Койки</option>
            </select>
          </label>

          <label>
            Символ после числа
            <input
              :value="item.suffix ?? ''"
              type="text"
              placeholder="Например, +"
              @input="updateStat(index, 'suffix', $event.target.value)"
            />
          </label>
        </div>

        <button type="button" class="add-button" @click="stats.add()">
          + Добавить показатель
        </button>
      </template>

      <template v-else-if="block.type === 'tabs'">
        <p>Каждая вкладка содержит собственные блоки. После добавления укажите её название в открывшихся настройках.</p>
        <ol><li v-for="(panel,index) in block.children ?? []" :key="panel.id">
          {{ panel.settings?.title || `Вкладка ${index + 1} — укажите название` }}{{ panel.hidden ? ' (скрыта)' : '' }}
          <span v-if="!panel.children?.some(child=>!child.hidden)"> — нет видимого содержимого</span>
          <button v-if="builderCommands" type="button" class="editor-button editor-button--compact" :disabled="index===0" @click="builderCommands.move(panel.id,block.id,index-1)">Выше</button>
          <button v-if="builderCommands" type="button" class="editor-button editor-button--compact" :disabled="index===(block.children.length-1)" @click="builderCommands.move(panel.id,block.id,index+1)">Ниже</button>
        </li></ol>
        <button v-if="builderCommands" type="button" class="editor-button" @click="builderCommands.insert('section',block.id)">Добавить вкладку</button>
      </template>
      <template v-else-if="LAYOUTS[block.type]">
        <p>Добавляйте дочерние блоки через «+» в структуре. Оформление соответствует выбранной компоновке.</p>
      </template>
      <template v-else>
        <label for="block-title">Заголовок</label>
        <input
          id="block-title"
          :value="settings.title ?? ''"
          type="text"
          placeholder="Введите заголовок"
          @input="updateSetting('title', $event.target.value)"
        />

        <div v-if="['contacts', 'departments'].includes(block.type)" id="formatted-block-description">Описание</div>
        <RichTextEditor v-if="['contacts', 'departments'].includes(block.type)"
          :key="block.id" aria-labelledby="formatted-block-description" min-height="7rem"
          :model-value="settings.descriptionHtml ?? resolveRichText(undefined, settings.description)"
          @edit="(value, group) => updateSetting('descriptionHtml', value, group)"
        />
        <label v-else for="block-description">Описание</label>
        <textarea
          v-if="!['contacts', 'departments'].includes(block.type)"
          id="block-description"
          :value="settings.description ?? ''"
          rows="5"
          placeholder="Введите описание блока"
          @input="updateSetting('description', $event.target.value)"
        ></textarea>
      </template>
      </div>

      <details :key="block.id" class="block-diagnostics">
        <summary>Сведения о блоке</summary>
        <dl>
          <dt>Тип</dt><dd>{{ block.type }}</dd>
          <dt>ID</dt><dd>{{ block.id }}</dd>
        </dl>
      </details>
    </template>
  </section>
</template>

<style scoped>
.block-diagnostics {
  color: var(--editor-ink-soft);
  font-size: 12px;
}

.block-diagnostics summary {
  cursor: pointer;
}

.block-diagnostics dl {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 4px 8px;
}

.block-diagnostics dd {
  margin: 0;
  overflow-wrap: anywhere;
  user-select: text;
}

.settings {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
  overflow: visible;
  padding-bottom: 12px;
  box-sizing: border-box;
}

.settings-heading {
  position: sticky;
  top: 0;
  z-index: 8;
  display: grid;
  gap: var(--editor-space-2);
  padding: var(--editor-space-1) 0 var(--editor-space-2);
  background: var(--editor-surface);
}

.settings-heading h2 {
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 15px;
}

label {
  color: #344b5f;
  font-size: 13px;
  font-weight: 600;
}

input,
textarea,
select {
  box-sizing: border-box;
  width: 100%;
  min-width: 0;
  padding: 10px;
  border: 1px solid #ccd9e2;
  border-radius: 6px;
  color: #233447;
  background: #fff;
  font: inherit;
}

textarea {
  resize: vertical;
}

.empty,
.hint {
  margin: 0;
  color: #64788a;
  font-size: 12px;
  line-height: 1.6;
}

.settings-description {
  color: #64788a;
  font-size: 12px;
  line-height: 1.5;
}

.settings-tabs {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(0, 1fr);
  gap: var(--editor-space-1);
  padding: var(--editor-space-1);
  border-radius: var(--editor-radius-md);
  background: var(--editor-canvas);
}

.settings-tabs button {
  min-height: var(--editor-control-height);
  border: 1px solid transparent;
  border-radius: var(--editor-radius-sm);
  color: var(--editor-ink-soft);
  font-size: var(--editor-control-font);
  font-weight: 600;
  cursor: pointer;
}

.settings-tabs button:hover {
  color: var(--editor-ink);
}

.settings-tabs button.active {
  background: var(--editor-surface);
  color: var(--editor-ink);
  border-color: var(--editor-border);
  border-bottom-color: var(--editor-selected-border);
}

.settings-tab-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

.settings-tab-panel input[readonly] {
  background: #f3f4f6;
  color: #52616e;
}

/* UI 2.0.1: statistic editor headings */

.stat-editor {
  min-width: 0;
  box-sizing: border-box;
}

.stat-editor-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  min-width: 0;
  margin-bottom: 10px;
}

.stat-editor-heading strong {
  flex: 1 1 130px;
  min-width: 0;
  overflow-wrap: anywhere;
}

.stat-editor-heading .remove-button {
  flex: 0 0 auto;
  position: static;
  margin: 0;
}
</style>
