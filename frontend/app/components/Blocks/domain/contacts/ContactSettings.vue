<script setup>
import { inject } from 'vue'
import SettingsField from '../../../ui/SettingsField.vue'
import { contactLayout, isContactsPage } from '~/shared/contactDirectory.js'
import LinkPicker from '../../../ui/LinkPicker.vue'
import { apiRequest } from '../../../../api/index.js'
import { contactExtraLink, publishedContactSource } from '~/shared/contactDirectory.js'
import { mapEmbedUrl, yandexMapUrl } from '~/shared/contactLinks.js'
import { filterContacts, identifyContacts, siteContactPresentation, contactSourcePlacement, contactMethods, contactMethodHref } from '~/shared/contactDirectory.js'

const props = defineProps({ type: String, blockId: String, directoryMode: Boolean, settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting', 'replace-settings'])
const siteEditor = inject('siteContactsEditor', null)
const layoutId = 'contact-layout-' + props.blockId
const layout = computed(() => contactLayout(props.settings, isContactsPage(siteEditor?.page.value)))
const placement = computed(() => contactSourcePlacement(siteEditor?.blocks.value ?? [], props.blockId))
const sitePreview = computed(() => siteContactPresentation(siteEditor?.blocks.value ?? []))
const isMainPage = computed(() => siteEditor?.page.value?.slug === 'contacts' && !siteEditor.page.value.parent)
function setMain(value) {
  if (value && !placement.value.canAssign) return
  emit('update-setting','siteContacts',value)
}
const entries = computed(() => props.settings.entries ?? [])
const draftContacts = siteEditor?.page.value?.slug === 'centers'
const published = !props.directoryMode && props.type === 'contactDirectory'
  ? (draftContacts ? useContactDraft() : usePublishedContacts()) : null
const availableContacts = computed(() => (publishedContactSource(published?.data.value)?.entries ?? []).filter(entry => entry.id && entry.name?.trim()))
const selectedIds = computed(() => props.settings.selectedContactIds ?? [])
function selectContact(id, checked) {
  const blocks = published?.data.value
  const source = publishedContactSource(blocks)
  const sourceBlock = source && blocks.find(block => block.settings === source)
  if (!sourceBlock?.id) return
  // Commit both fields in a single document operation: two events can read stale props.
  const ids = checked ? [...new Set([...selectedIds.value, id])] : selectedIds.value.filter(value => value !== id)
  emit('replace-settings', { ...props.settings, sourceBlockId: sourceBlock.id, selectedContactIds: ids })
}
const search = ref('')
const scope = ref('general')
const departments = ref([])
const departmentError = ref(false)
onMounted(async () => {
  if (!props.directoryMode) return
  try { departments.value = (await apiRequest('/cms/service-link-options/')).departments }
  catch { departmentError.value = true }
})
const openedEntry = ref(null)
const newEntry = ref(null)
const contactList = ref(null)
const visibleEntries = computed(() => {
  const found = new Set(filterContacts(entries.value,search.value))
  const rows = entries.value.map((entry,index)=>({entry,index})).filter(({entry})=>found.has(entry)
    && (!props.directoryMode || (entry.scope ?? 'general') === scope.value))
  const position = rows.findIndex(({ entry }) => entry.id && entry.id === newEntry.value)
  if (position > 0) rows.unshift(...rows.splice(position, 1))
  return rows
})
const fields = {address:'Адрес', hours:'График работы', group:'Группа контактов (необязательно)'}
function nameWithoutAddress(entry) {
  const name=entry.name?.trim(),address=entry.address?.trim()
  if(!address || !name?.endsWith(address))return null
  return name.slice(0,-address.length).replace(/[\s—–-]+$/,'') || null
}
function onEntryToggle(event) {
  if(!event.target.classList.contains('contact-entry') || !event.target.open)return
  for(const other of event.target.parentElement.querySelectorAll('.contact-entry[open]'))if(other!==event.target)other.open=false
}
function updateMethod(index, methodIndex, key, value) {
  const methods=contactMethods(entries.value[index]).map(method=>({...method}))
  methods[methodIndex][key]=value
  updateEntry(index,'methods',methods)
}
function addMethod(index,kind) {
  const methods=contactMethods(entries.value[index])
  if(methods.length<20) updateEntry(index,'methods',[...methods,{kind,label:'',value:''}])
}
function removeMethod(index,methodIndex) { updateEntry(index,'methods',contactMethods(entries.value[index]).filter((_,i)=>i!==methodIndex)) }
function writeEntries(value) { emit('update-setting','entries',identifyContacts(value)) }
function moveEntry(index,direction) {
  const next=[...entries.value],target=index+direction
  if(target<0 || target>=next.length)return
  ;[next[index],next[target]]=[next[target],next[index]]
  writeEntries(next)
}
function duplicateEntry(index) {
  const next=identifyContacts(entries.value)
  next.splice(index+1,0,{...next[index],id:crypto.randomUUID()})
  writeEntries(next)
}

async function addEntry() {
  search.value = ''
  const next=identifyContacts([...entries.value, { name: '', group:'', address: '', hours: '', phone: '',email:'',methods:[{kind:'phone',label:'',value:''}], ...(props.directoryMode ? { scope: scope.value } : {}) }])
  openedEntry.value=next.at(-1).id
  if (props.directoryMode) newEntry.value = openedEntry.value
  writeEntries(next)
  if (props.directoryMode) {
    await nextTick()
    contactList.value?.querySelector('[data-new-contact] input')?.focus()
  }
}

function finishAdding() {
  newEntry.value = null
  openedEntry.value = null
}

defineExpose({ finishAdding })

function updateEntry(index, key, value) {
  writeEntries(entries.value.map((entry, i) =>
    i === index ? { ...entry, [key]: value } : entry,
  ))
}
function suggestExtraLink(index,contact) {
  const entry=entries.value[index]
  if(entry.linkText?.trim())return
  writeEntries(entries.value.map((row,i)=>i===index?{...row,linkUrl:contact.url,linkText:contact.label}:row))
}
</script>

<template>
  <div class="contact-settings">
  <label>Заголовок
    <input :value="settings.title" @input="emit('update-setting', 'title', $event.target.value)" />
  </label>
  <template v-if="type === 'contactMap'">
    <label>Адрес для посетителей
      <input :value="settings.address" @input="emit('update-setting', 'address', $event.target.value)" />
    </label>
    <p>Адрес и инструкция проезда доступны без карты. Укажите проверенное место назначения; карта в подвале не используется.</p>
    <label>Ссылка для встраивания карты
      <input type="url" :value="settings.mapUrl" @change="emit('update-setting', 'mapUrl', $event.target.value.trim())" />
    </label>
    <p v-if="settings.mapUrl && !mapEmbedUrl(settings.mapUrl)" role="status">Укажите ссылку на виджет Яндекс Карт или встраиваемую карту OpenStreetMap.</p>
    <p>Вставьте URL виджета Яндекс Карт или OpenStreetMap, а не HTML-код iframe. При пустом поле карта не показывается.</p>
    <label>Ссылка на маршрут в Яндекс Картах
      <input type="url" :value="settings.routeUrl" @change="emit('update-setting', 'routeUrl', $event.target.value.trim())" />
    </label>
    <p v-if="settings.routeUrl && !yandexMapUrl(settings.routeUrl, 'route')" role="status">Укажите ссылку на маршрут в Яндекс Картах.</p>
    <p>Без ссылки на маршрут посетитель увидит кнопку «Найти адрес на карте».</p>
  </template>
  <template v-else>
    <SettingsField v-if="!directoryMode" :for="layoutId" label="Отображение контактов"
      hint="Автоматически – до трёх контактов плитками, от четырёх списком.">
      <select :id="layoutId" :value="layout" @change="emit('update-setting', 'contactLayout', $event.target.value)">
        <option value="auto">Автоматически</option>
        <option value="tiles">Плитки</option>
        <option value="list">Список</option>
      </select>
    </SettingsField>
    <label><input type="checkbox" :checked="settings.searchable !== false" @change="emit('update-setting','searchable',$event.target.checked)" /> Поиск для посетителей</label>
    <p class="settings-hint">Поиск на сайте появляется, когда в справочнике больше трёх контактов.</p>
    <label v-if="!directoryMode && !settings.siteContacts">Источник контактов
      <select :value="settings.contactMode ?? 'local'" @change="emit('update-setting', 'contactMode', $event.target.value)">
        <option value="local">Добавить вручную</option>
        <option value="selected">Выбрать из общего справочника</option>
      </select>
    </label>
    <template v-if="!directoryMode && !settings.siteContacts && settings.contactMode === 'selected'">
      <p v-if="draftContacts">Показан черновик контактов. Перед публикацией страницы опубликуйте выбранные записи в общем справочнике.</p>
      <p v-else-if="!availableContacts.length">Контакты появятся здесь после публикации общего справочника.</p>
      <label v-for="entry in availableContacts" :key="entry.id">
        <input type="checkbox" :checked="selectedIds.includes(entry.id)" @change="selectContact(entry.id, $event.target.checked)" />
        {{ entry.name }}
      </label>
    </template>
    <template v-else>
    <label v-if="directoryMode">Список контактов
      <select v-model="scope">
        <option value="general">Общие контакты</option>
        <option value="department">Контакты подразделений</option>
      </select>
    </label>
    <div class="contacts-toolbar"><strong>Контакты · {{ directoryMode ? visibleEntries.length : entries.length }}</strong><button type="button" class="contact-add" :disabled="entries.length>=100" @click="addEntry">Добавить контакт</button></div>
    <label v-if="entries.length>3 || search">Найти запись
      <input v-model="search" type="search" placeholder="Название, группа, адрес, телефон или почта" />
    </label>
    <p v-if="search.trim() && !visibleEntries.length" role="status">Контакты не найдены.</p>
    <div ref="contactList">
    <details class="contact-entry" v-for="{ entry, index } in visibleEntries" :key="entry.id || index" :open="entry.id === openedEntry" :data-new-contact="entry.id && entry.id === newEntry ? '' : undefined" @toggle="onEntryToggle">
      <summary><span>{{ entry.name || `Новый контакт` }}</span><small>{{ contactMethods(entry).find(method=>method.value)?.value || 'Добавьте телефон или почту' }}</small></summary>
      <p v-if="!entry.name?.trim()" role="status">Укажите название, понятное посетителю.</p>
      <label>Название контакта<input maxlength="500" :value="entry.name" placeholder="Например, регистратура поликлиники" @input="updateEntry(index,'name',$event.target.value)" /></label>
      <template v-if="directoryMode">
        <label>Вид контакта
          <select :value="entry.scope ?? 'general'" @change="updateEntry(index,'scope',$event.target.value); scope=$event.target.value">
            <option value="general">Общий контакт</option>
            <option value="department">Контакт подразделения</option>
          </select>
        </label>
        <label v-if="entry.scope === 'department'">Подразделение
          <select :value="entry.departmentId ?? ''" @change="updateEntry(index,'departmentId',$event.target.value)">
            <option value="">Не выбрано</option>
            <option v-if="entry.departmentId && !departments.some(row => row.id === entry.departmentId)" :value="entry.departmentId">Ранее выбранное подразделение</option>
            <option v-for="row in departments" :key="row.id" :value="row.id">{{ row.title }}</option>
          </select>
        </label>
        <p v-if="entry.scope === 'department' && departmentError" role="status">Не удалось загрузить подразделения.</p>
      </template>
      <button v-if="nameWithoutAddress(entry)" type="button" @click="updateEntry(index,'name',nameWithoutAddress(entry))">Убрать повтор адреса из названия</button>
      <label>Для каких обращений<textarea maxlength="500" rows="2" :value="entry.purpose" placeholder="Например, запись на приём и уточнение расписания" @input="updateEntry(index,'purpose',$event.target.value)" /></label>
      <details class="optional-fields"><summary>Адрес, график и группа</summary>      <label v-for="(label, key) in fields" :key="key">{{ label }}
        <input type="text" :maxlength="key === 'group' ? 200 : 500" :value="entry[key]" @input="updateEntry(index, key, $event.target.value)" />
      </label>
</details>
      <fieldset v-for="(method, methodIndex) in contactMethods(entry)" :key="methodIndex">
        <legend>{{ method.kind === 'phone' ? 'Телефон' : 'Электронная почта' }} {{ methodIndex + 1 }}</legend>

        <label>Назначение (например, запись на приём)<input maxlength="200" :value="method.label" @input="updateMethod(index,methodIndex,'label',$event.target.value)" /></label>
        <label>{{ method.kind === 'phone' ? 'Номер телефона' : 'Адрес почты' }}<input :type="method.kind === 'phone' ? 'tel' : 'email'" :maxlength="method.kind === 'phone' ? 500 : 254" :value="method.value" @input="updateMethod(index,methodIndex,'value',$event.target.value)" /></label>
        <p v-if="!method.value.trim() || !contactMethodHref(method)" role="status">{{ method.kind === 'phone' ? 'Укажите один номер из 11 цифр с кодом 7 или 8.' : 'Укажите корректный адрес почты.' }} До исправления ссылка не будет активна.</p>
        <button type="button" @click="removeMethod(index,methodIndex)">Удалить способ связи</button>
      </fieldset>
      <div class="contact-actions"><button type="button" :disabled="contactMethods(entry).length>=20" @click="addMethod(index,'phone')">Добавить телефон</button><button type="button" :disabled="contactMethods(entry).length>=20" @click="addMethod(index,'email')">Добавить почту</button></div>
      <div class="optional-fields">
        <label><input type="checkbox" :checked="entry.showLink === true" @change="updateEntry(index,'showLink',$event.target.checked)" /> Добавить ссылку</label>
        <template v-if="entry.showLink === true">
          <p>Дополнительная информация для посетителя: например, проезд или страница отделения.</p>
          <LinkPicker label="Куда перейти" :model-value="entry.linkUrl || ''" @update:model-value="updateEntry(index,'linkUrl',$event)" @select-contact="suggestExtraLink(index,$event)" />
          <label>Текст ссылки<input maxlength="200" :value="entry.linkText || ''" placeholder="Например, как добраться" @input="updateEntry(index,'linkText',$event.target.value)" /></label>
          <p v-if="!contactExtraLink(entry)" role="status">Выберите страницу или укажите корректный адрес и понятный текст. До заполнения ссылка посетителю не показывается.</p>
        </template>
        <p v-else-if="entry.linkUrl || entry.linkText" class="settings-hint">Ссылка скрыта. Адрес и подпись сохраняются при выключении.</p>
      </div>
      <template v-if="settings.siteContacts && !directoryMode && entry.scope !== 'department'">
        <label><input type="checkbox" :checked="entry.inHeader" @change="updateEntry(index, 'inHeader', $event.target.checked)" /> Показывать телефоны этой записи в шапке сайта</label>
        <p v-if="entry.inHeader && (!entry.name?.trim() || !contactMethods(entry).some(method=>method.kind==='phone' && contactMethodHref(method)))" role="status">Для шапки нужны название контакта и корректный телефон.</p>
        <label><input type="checkbox" :checked="entry.inFooter !== false" @change="updateEntry(index,'inFooter',$event.target.checked)" /> Показывать телефоны в подвале сайта</label>
      </template>
      <button type="button" :disabled="entry.id === newEntry || Boolean(search.trim()) || index===0" @click="moveEntry(index,-1)">Выше</button>
      <button type="button" :disabled="entry.id === newEntry || Boolean(search.trim()) || index===entries.length-1" @click="moveEntry(index,1)">Ниже</button>
      <button type="button" :disabled="entries.length>=100" @click="duplicateEntry(index)">Дублировать</button>
      <button type="button" @click="writeEntries(entries.filter((_, i) => i !== index))">Удалить контакт {{ index + 1 }}</button>
    </details>
    </div>
    <p v-if="search.trim()">Для изменения порядка очистите поиск.</p>
    <p v-if="!directoryMode" class="settings-hint">Изменения попадут в черновик страницы. Чтобы показать их посетителям, сохраните и отдельно опубликуйте страницу.</p>
    <details v-if="!directoryMode" class="site-preview"><summary>Использование контактов в шапке и подвале</summary>
    <template v-if="!directoryMode">
    <label><input type="checkbox" :checked="settings.siteContacts" :disabled="!settings.siteContacts && !placement.canAssign" @change="setMain($event.target.checked)" /> Основные контакты сайта</label>
    <p>Эта настройка выбирает источник телефонов и адреса для шапки и подвала. Сначала сохраните черновик, затем отдельно опубликуйте страницу «Контакты», чтобы обновить сайт.</p>
    <p v-if="!placement.found" role="status">Для назначения основных контактов откройте блок в редакторе страницы.</p>
    <p v-else-if="!placement.root" role="status">Основной справочник нужно разместить на основном уровне страницы, вне вкладок, колонок и других блоков. Здесь можно оставить дополнительные контакты.</p>
    <p v-else-if="placement.hidden" role="status">Скрытый справочник не используется в шапке и подвале. Сначала сделайте его видимым.</p>
    <p v-else-if="!placement.canAssign && !settings.siteContacts" role="status">На странице уже выбран другой основной справочник. Чтобы выбрать этот, сначала снимите отметку с прежнего.</p>
    <p v-if="placement.sourceCount > 1" role="alert">Выбрано несколько основных справочников. Оставьте отметку только у одного: иначе телефоны и адрес не будут выбраны для сайта.</p>
    <p v-if="!isMainPage" role="status">Это другая страница или отдельный черновик для проверки. Его публикация сама по себе не обновит контакты сайта. Согласованный справочник должен находиться на основной странице /contacts/.</p>
    </template>
    <label v-if="settings.siteContacts">Основной адрес больницы
      <input :value="settings.address" @input="emit('update-setting', 'address', $event.target.value)" />
    </label>
    <label v-if="settings.siteContacts">Основной график работы
      <input :value="settings.hours" @input="emit('update-setting', 'hours', $event.target.value)" />
    </label>
    <p v-if="settings.siteContacts">График отображается в этом справочнике на странице. В шапке и подвале используются телефоны и адрес. Карта в подвал не добавляется.</p>
    <details v-if="siteEditor" class="site-preview">
      <summary>Предварительный вид контактов шапки и подвала</summary>
      <p>Показано текущее наполнение редактора, а не действующая опубликованная версия сайта.</p>
      <p v-if="!sitePreview.available" role="status">Не выбран единственный видимый основной справочник. Ниже показано состояние недоступности контактов.</p>
      <section aria-label="Предварительный вид контактов шапки">
        <h3>Шапка</h3>
        <p v-if="!sitePreview.header.length">Телефоны временно недоступны</p>
        <ul v-else><li v-for="contact in sitePreview.header" :key="contact.label + contact.phoneLink"><strong>{{ contact.label }}</strong><br /><a :href="`tel:${contact.phoneLink}`">{{ contact.phone }}</a></li></ul>
        <p>{{ sitePreview.address }}</p>
      </section>
      <section aria-label="Предварительный вид контактов подвала">
        <h3>Подвал</h3>
        <p v-if="!sitePreview.contacts.some(contact=>contact.inFooter)">Телефоны временно недоступны</p>
        <ul v-else><li v-for="contact in sitePreview.contacts.filter(contact=>contact.inFooter)" :key="contact.label + contact.phoneLink"><strong>{{ contact.label }}</strong><br /><a :href="`tel:${contact.phoneLink}`">{{ contact.phone }}</a></li></ul>
        <p>{{ sitePreview.address }}</p>
        <p>Ссылка «Все контакты» ведёт в раздел контактов. Карта в подвале не используется.</p>
      </section>
    </details>
    </details>
    </template>
  </template>
  </div>
</template>

<style scoped>
.contact-settings {font-size:14px;line-height:1.45;color:var(--aokb-ink);min-width:0}
.contact-settings label {display:grid;gap:6px;margin:12px 0;font-size:13px;font-weight:600}
.contact-settings label:has(input[type=checkbox]) {display:flex;align-items:flex-start;gap:8px;font-weight:400}
.contact-settings :is(input:not([type=checkbox]),textarea,select) {width:100%;box-sizing:border-box;font:inherit;font-weight:400;padding:9px 10px;border:1px solid var(--aokb-line);border-radius:var(--aokb-field-radius);background:white;color:inherit;min-width:0}
.contact-settings button {font:inherit;font-size:13px;line-height:1.35;padding:8px 10px;border:1px solid var(--aokb-line);border-radius:6px;background:white;color:inherit;cursor:pointer;margin:3px 3px 3px 0;white-space:normal}
.contact-settings button:disabled {opacity:.5;cursor:default}
.contact-settings button.contact-add {background:var(--aokb-accent);border-color:var(--aokb-accent);font-weight:600;color:#252d37}
.contact-settings .contacts-toolbar {display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:20px 0 12px}
.contact-settings summary {font-size:14px;line-height:1.45;cursor:pointer;font-weight:600;overflow-wrap:anywhere}
.contact-settings small {display:block;margin:4px 0 0 16px;font-size:12px;font-weight:400;color:var(--aokb-muted)}
.contact-settings .contact-entry {padding:12px;border:1px solid var(--aokb-line);border-radius:var(--aokb-card-radius);margin:8px 0;background:white}
.contact-settings .contact-entry[open] {border-left:3px solid var(--aokb-accent)}
.contact-settings [data-new-contact] input {scroll-margin-top:9rem}
.contact-settings fieldset {min-width:0;padding:10px;border:1px solid var(--aokb-line);border-radius:6px;margin:14px 0}
.contact-settings legend {font-size:13px;font-weight:600;padding:0 4px}
.contact-settings .optional-fields {margin:14px 0;padding:10px;background:var(--aokb-soft);border-radius:6px}
.contact-settings .optional-fields summary {font-size:13px;font-weight:400}
.contact-settings .site-preview {margin:18px 0 0;padding:12px;border-top:1px solid var(--aokb-line)}
.contact-settings .site-preview summary {font-size:13px;font-weight:400}
.contact-settings .site-preview section {padding:10px;background:var(--aokb-soft)}
.contact-settings .site-preview h3 {font-size:14px}
.contact-settings p {font-size:12px;line-height:1.5;margin:8px 0}
.contact-settings .settings-hint {color:var(--aokb-muted)}
.contact-settings :is(button,input,textarea,summary):focus-visible {outline:2px solid var(--aokb-accent);outline-offset:2px}
</style>
