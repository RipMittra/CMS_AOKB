<script setup>
import { computed, inject, ref } from 'vue'
import { apiRequest } from '../../../api/index.js'
import { directoryRecord, localUnitChanges, sameUnitContent } from '../../../shared/blocks/medicalDirectory.js'
const props = defineProps({ block: { type: Object, required: true }, disabled: Boolean })
const editor = inject('catalogEditor')
const comparison = ref(null), busy = ref(false), error = ref(''), notice = ref('')
const local = computed(() => localUnitChanges(props.block))
const source = computed(() => comparison.value ? localUnitChanges(directoryRecord(comparison.value.record)) : null)
function text(value) {
  const walk = nodes => nodes.flatMap(b => [b.data?.descriptionHtml?.replace(/<[^>]*>/g, ' ') || b.data?.description || b.data?.text || b.data?.title || b.name || b.type, ...walk(b.children ?? [])])
  return walk(value.content.blocks).join('\n\n')
}
async function compare() {
  const scope = editor.scope.value, id = props.block.id, before = JSON.stringify(editor.getRecord(id))
  const path = '/cms/medical-' + (props.block.type === 'catalogEntry' ? 'centers/' : 'departments/') + props.block.settings.directoryId + '/published/'
  busy.value = true; error.value = ''; notice.value = ''; comparison.value = null
  try {
    const record = await apiRequest(path)
    if (editor.scope.value !== scope || props.block.id !== id || JSON.stringify(editor.getRecord(id)) !== before) throw new Error('Страница изменилась. Повторите сравнение.')
    if (record.id !== props.block.settings.directoryId || record.published_revision !== record.draft_revision) throw new Error('Получена другая запись.')
    directoryRecord(record)
    comparison.value = { record, scope, id, before }
  } catch (e) { error.value = e.message }
  finally { busy.value = false }
}
function apply(keepPageDescription = false) {
  try {
    const c = comparison.value
    if (!c || editor.scope.value !== c.scope || props.block.id !== c.id || JSON.stringify(editor.getRecord(c.id)) !== c.before) throw new Error('Страница изменилась. Повторите сравнение.')
    editor.applyPublishedDirectory(c.id, c.record, keepPageDescription)
    comparison.value = null
    notice.value = 'Утверждённые сведения применены к черновику страницы. Сохраните и опубликуйте страницу после проверки. Отделения центра обновляются отдельно.'
  } catch (e) { error.value = e.message }
}
</script>

<template>
  <section class="published-source" aria-label="Утверждённые сведения для страницы">
    <h3>Подготовка страницы к публикации</h3>
    <p>Можно применить название, краткое описание и график из справочника и сохранить блоки, заполненные на странице.</p>
    <button type="button" class="editor-button" :disabled="disabled || busy" @click="compare">Сравнить с опубликованными сведениями</button>
    <template v-if="comparison">
      <p>{{ sameUnitContent(local, source) ? 'Содержимое совпадает. Применение подтвердит источник для публикации страницы.' : 'Содержимое отличается. Проверьте оба варианта перед заменой.' }}</p>
      <div><strong>На странице</strong><p>{{ local.title }}</p><p>{{ local.summary }}</p><p>{{ local.hours }}</p><pre>{{ text(local) }}</pre></div>
      <div><strong>Опубликовано в справочнике</strong><p>{{ source.title }}</p><p>{{ source.summary }}</p><p>{{ source.hours }}</p><pre>{{ text(source) }}</pre></div>
      <p>Выбранный вариант включает все блоки описания, в том числе изображения и таблицы. Список и порядок отделений центра сохраняются.</p>
      <button type="button" class="editor-button editor-button--primary" :disabled="disabled || busy" @click="apply(true)">Обновить основные сведения и сохранить блоки страницы</button>
      <button type="button" class="editor-button" :disabled="disabled || busy" @click="apply()">Применить сведения и блоки из справочника</button>
      <button type="button" class="editor-button" @click="comparison = null">Закрыть без изменений</button>
    </template>
    <p v-if="error" role="alert">{{ error }}</p><p v-if="notice" role="status">{{ notice }}</p>
  </section>
</template>

<style scoped>
.published-source {display:grid;gap:8px;padding:10px;border:1px solid var(--editor-border);border-radius:6px;background:var(--editor-surface)}
h3 {margin:0;font-size:14px}p,pre {margin:0;font-size:13px;overflow-wrap:anywhere}
pre {font-family:inherit;white-space:pre-wrap;max-height:180px;overflow:auto}
[role=alert] {color:var(--editor-danger)}
</style>
