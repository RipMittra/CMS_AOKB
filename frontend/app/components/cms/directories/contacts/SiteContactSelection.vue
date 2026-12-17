<script setup>
import { contactMethods, contactMethodHref } from '~/shared/contactDirectory.js'

const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
const entries = computed(() => props.settings.entries ?? [])
const choices = computed(() => entries.value.filter(entry =>
  entry.scope !== 'department' && entry.name?.trim() &&
  contactMethods(entry).some(method => method.kind === 'phone' && contactMethodHref(method))))

function update(id, field, checked) {
  emit('update-setting', 'entries', entries.value.map(entry => entry.id === id ? { ...entry, [field]: checked } : entry))
}
</script>

<template>
  <section class="site-contact-selection">
    <h2>Контакты в шапке и подвале</h2>
    <p>Выберите общие контакты с проверенным телефоном. Сохранение меняет черновик справочника; на сайте выбор появится после отдельной публикации.</p>
    <p v-if="!choices.length">Добавьте и сохраните общий контакт с телефоном, чтобы выбрать его здесь.</p>
    <div v-else class="selection-columns">
      <fieldset><legend>Шапка сайта</legend>
        <label v-for="entry in choices" :key="entry.id"><input type="checkbox" :checked="entry.inHeader === true" @change="update(entry.id, 'inHeader', $event.target.checked)" />{{ entry.name }}</label>
      </fieldset>
      <fieldset><legend>Подвал сайта</legend>
        <label v-for="entry in choices" :key="entry.id"><input type="checkbox" :checked="entry.inFooter !== false" @change="update(entry.id, 'inFooter', $event.target.checked)" />{{ entry.name }}</label>
      </fieldset>
    </div>
  </section>
</template>

<style scoped>
.site-contact-selection h2{font-size:19px;font-weight:700;margin:20px 0 8px}.site-contact-selection p{color:var(--editor-ink-soft);margin:0 0 16px}.selection-columns{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}.selection-columns fieldset{border:1px solid var(--editor-border);border-radius:var(--editor-radius-md);padding:16px;min-width:0}.selection-columns legend{font-weight:600;padding:0 4px}.selection-columns label{display:flex;align-items:start;gap:8px;margin:12px 0}.selection-columns input{margin-top:4px;accent-color:var(--editor-accent)}@media(max-width:700px){.selection-columns{grid-template-columns:1fr}}
</style>
