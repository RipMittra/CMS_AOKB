<script setup>
import { computed } from 'vue'
import CollectionEditor from '../../../builder/settings/CollectionEditor.vue'
import LinkPicker from '../../../ui/LinkPicker.vue'
import { useSettingsCollection } from '../../../../composables/useSettingsCollection.js'
import { tileItems, safeTileUrl } from '../../../../shared/blocks/infoTiles.js'
const props = defineProps({ settings: { type: Object, default: () => ({}) } })
const emit = defineEmits(['update-setting'])
const items = computed(() => tileItems(props.settings))
const makeId = () => typeof crypto !== 'undefined' && crypto.randomUUID ? crypto.randomUUID() : `tile-${Date.now()}-${Math.random().toString(36).slice(2)}`
const tiles = useSettingsCollection(
  () => items.value,
  value => emit('update-setting', 'items', value),
  () => ({ id: makeId(), title: 'Новая плитка', description: '', actionType: 'none', actionUrl: '', visualType: 'none',
    icon: 'information', imageUrl: '', imageAlt: '', backgroundColor: '#ffffff', textColor: '#23313e', accentColor: '#f56f00' }),
)
const updateItem = tiles.update
function duplicate(index) {
  const next = [...items.value]
  next.splice(index + 1, 0, { ...JSON.parse(JSON.stringify(next[index])), id: makeId() })
  emit('update-setting', 'items', next)
}
function setActionType(index, value) {
  // Never reuse a URL from a previous action type accidentally.
  const next = items.value.map((item, i) => i === index ? { ...item, actionType: value, actionUrl: '' } : item)
  emit('update-setting', 'items', next)
}
function isSafeImage(value) {
  const url = String(value || '').trim()
  if (url.startsWith('/') && !url.startsWith('//') && !url.includes('\\') && !/[\u0000-\u001f]/.test(url)) return true
  try { return ['https:', 'http:'].includes(new URL(url).protocol) } catch { return false }
}
function isValid(tile) {
  const type = tile.actionType || 'none'
  const value = String(tile.actionUrl || '').trim()
  if (type === 'none' || !value) return true
  return Boolean(safeTileUrl(value,type==='internal'))
}
</script>

<template>
  <div class="tile-settings">
    <label>Заголовок блока <input :value="settings.title || ''" @input="emit('update-setting', 'title', $event.target.value)" /></label>
    <label>Описание блока <textarea :value="settings.description || ''" rows="3" @input="emit('update-setting', 'description', $event.target.value)" /></label>
    <label><input type="checkbox" :checked="settings.searchable === true" @change="emit('update-setting','searchable',$event.target.checked)" /> Включить поиск</label>
    <label><input type="checkbox" :checked="settings.filterable === true" @change="emit('update-setting','filterable',$event.target.checked)" /> Фильтр по категориям</label>
    <p class="note">Размер, сетка и цвета плиток находятся во вкладке «Стиль».</p>
    <CollectionEditor title="Карточки плиток" :items="items"
      :item-title="(tile, index) => 'Плитка ' + (index + 1) + ' · ' + (tile.title || 'Без названия')"
      add-label="Добавить плитку" remove-label="Удалить плитку" :open-first="false"
      @add="tiles.add" @move="tiles.move" @remove="tiles.remove">
      <template #default="{ item: tile, index }">
      <label>Заголовок <input :value="tile.title || ''" @input="updateItem(index, 'title', $event.target.value)" /></label>
      <label>Категория <input :value="tile.category || ''" maxlength="200" @input="updateItem(index, 'category', $event.target.value)" /></label>
      <button type="button" @click="duplicate(index)">Дублировать карточку</button>
      <label>Описание <textarea :value="tile.description || ''" rows="3" @input="updateItem(index, 'description', $event.target.value)" /></label>
      <label>Оформление плитки
        <select :value="tile.visualType || 'none'" @change="updateItem(index, 'visualType', $event.target.value)">
          <option value="none">Только текст</option><option value="icon">Иконка</option><option value="image">Изображение</option>
        </select>
      </label>
      <label v-if="tile.visualType === 'icon'">Иконка
        <select :value="tile.icon || 'information'" @change="updateItem(index, 'icon', $event.target.value)">
          <option value="information">Информация</option><option value="calendar">Календарь</option>
          <option value="document">Документ</option><option value="heart">Сердце</option>
          <option value="phone">Телефон</option><option value="location">Местоположение</option>
          <option value="people">Люди</option><option value="arrow">Стрелка</option>
        </select>
      </label>
      <template v-if="tile.visualType === 'image'">
        <label>URL изображения <input :value="tile.imageUrl || ''" placeholder="https://... или /images/..." @input="updateItem(index, 'imageUrl', $event.target.value)" /></label>
        <label>Описание изображения (alt) <input :value="tile.imageAlt || ''" @input="updateItem(index, 'imageAlt', $event.target.value)" /></label>
        <p v-if="tile.imageUrl && !isSafeImage(tile.imageUrl)" class="error" role="alert">Допустимы только http(s) и локальный путь с /.</p>
      </template>
      <label>Действие при нажатии
        <select :value="tile.actionType || 'none'" @change="setActionType(index, $event.target.value)">
          <option value="none">Без действия</option>
          <option value="internal">Внутренняя страница</option>
          <option value="external">Внешний сайт</option>
          <option value="file">Документ</option>
          <option value="media">Медиа</option>
        </select>
      </label>
      <div v-if="tile.actionType && tile.actionType !== 'none'">
        {{ tile.actionType === 'internal' ? 'Путь страницы (например, /patients)' : tile.actionType === 'external' ? 'Адрес сайта (https://...)' : tile.actionType === 'file' ? 'URL документа (https://...)' : 'URL изображения или видео (https://...)' }}
        <LinkPicker :model-value="tile.actionUrl || ''" @update:model-value="updateItem(index, 'actionUrl', $event)" />
      </div>
      <p v-if="!isValid(tile)" class="error" role="alert">Недопустимый адрес: используйте путь с / или http(s); для внутренней страницы — только путь с /.</p>
      </template>
    </CollectionEditor>
    <p class="note">Изображения указываются по URL или локальному пути. Загрузка файлов на сервер будет добавлена отдельно.</p>
  </div>
</template>

<style scoped>
.tile-settings { display: grid; gap: 14px; }
.tile-settings label { display: grid; gap: 5px; font-size: 14px; }
.tile-settings input, .tile-settings textarea, .tile-settings select { width: 100%; box-sizing: border-box; padding: 8px; border: 1px solid var(--aokb-control-border); border-radius: 6px; font: inherit; }
.note { color: var(--aokb-muted); font-size: 12px; }
.error { color: #ad2626; font-size: 12px; margin: 0; }
</style>
