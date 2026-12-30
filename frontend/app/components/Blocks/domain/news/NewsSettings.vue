<script setup>
import { computed, ref } from 'vue'
import RichTextEditor from '~/components/ui/RichTextEditor.vue'
import LinkPicker from '~/components/ui/LinkPicker.vue'
import CollectionEditor from '../../../builder/settings/CollectionEditor.vue'
import MediaPicker from '../../../builder/settings/MediaPicker.vue'
import { useSettingsCollection } from '../../../../composables/useSettingsCollection.js'
import { defaultNewsItems, localNewsArchive } from '~/shared/news.js'
import { resolveRichText } from '~/utils/sanitize'
const props = defineProps({ settings: { type: Object, required: true }, directoryMode: Boolean })
const emit = defineEmits(['update-setting'])
const settings = computed(() => props.settings)
const introOpen = ref(false)
function updateSetting(key, value, group) { emit('update-setting', key, value, group) }
const newsItems = computed(() =>
  Array.isArray(settings.value.items) ? settings.value.items : defaultNewsItems,
)

const news = useSettingsCollection(
  () => newsItems.value,
  (items, group) => updateSetting('items', items, group),
  () => ({
    id: `news-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    category: 'Новости больницы',
    title: '',
    date: '',
    time: '',
    description: '',
    image: '',
    linkUrl: '',
  }),
)
const updateNewsItem = news.update
const selection = computed(() => Array.isArray(settings.value.selectedNewsIds) ? settings.value.selectedNewsIds : [])
const { data: published, error: publishedError, status: publishedStatus } = props.directoryMode
  ? { data: ref(null), error: ref(null), status: ref('idle') }
  : useFetch('/api/public/news/', { lazy: true, server: false, retry: 0 })
const publishedItems = computed(() => (published.value?.items ?? []).filter(item => item.id))

function selectNews(id, checked) {
  updateSetting('selectedNewsIds', checked ? [...selection.value, id] : selection.value.filter(value => value !== id))
}

function pinNewsItem(index, checked) {
  updateSetting('items', newsItems.value.map((item, itemIndex) => ({
    ...item,
    pinned: checked && itemIndex === index,
  })))
}

</script>

<template>
      <div class="editor-fields" :class="{ 'news-directory-fields': directoryMode }">
        <template v-if="!directoryMode">
          <label>Что показывать
            <select :value="settings.newsMode ?? 'latest'" @change="updateSetting('newsMode', $event.target.value)">
              <option value="latest">Последние новости</option>
              <option value="archive">Все новости карточками</option>
              <option value="selected">Выбрать новости</option>
            </select>
          </label>
          <div v-if="settings.newsMode === 'selected'">
            <p v-if="publishedStatus === 'pending'">Загружаем новости…</p>
            <p v-else-if="publishedError" role="alert">Не удалось загрузить список новостей.</p>
            <p v-else-if="!publishedItems.length">Сначала опубликуйте новости в админ-панели.</p>
            <label v-for="item in publishedItems" :key="item.id" class="pin-option">
              <input type="checkbox" :checked="selection.includes(item.id)" @change="selectNews(item.id, $event.target.checked)" />
              {{ item.title }}
            </label>
            <p v-if="selection.some(id => !publishedItems.some(item => item.id === id)) && publishedStatus === 'success'">
              Некоторые выбранные новости отсутствуют в опубликованном списке.
            </p>
          </div>
        </template>
        <CollectionEditor v-if="directoryMode || ((!settings.newsMode || settings.newsMode === 'latest') && !Array.isArray(published?.items))" title="Карточки новостей" :items="newsItems"
          :item-title="(item, index) => item.title || 'Новость ' + (index + 1)"
          add-label="Добавить новость" remove-label="Удалить новость"
          exclusive :open-first="false" @add="news.add" @move="news.move" @remove="news.remove">
          <template #hint>
            <p class="news-order-hint">На сайте закреплённая новость идёт первой, остальные — от новых к старым. Ручной порядок влияет на записи с одинаковой датой и временем.</p>
          </template>
          <template #default="{ item, index, open }">

            <label :for="`news-card-title-${index}`">Заголовок новости</label>
            <input
              :id="`news-card-title-${index}`"
              :value="item.title ?? ''"
              type="text"
              @input="updateNewsItem(index, 'title', $event.target.value)"
            />

            <label :for="`news-date-${index}`">Дата публикации</label>
            <input
              :id="`news-date-${index}`"
              type="date"
              :value="item.date ?? ''"
              @input="updateNewsItem(index, 'date', $event.target.value)"
            />

            <div :id="`news-card-description-${index}`">Краткий анонс</div>
            <RichTextEditor
              v-if="open"
              data-typography="compact" :aria-labelledby="`news-card-description-${index}`"
              min-height="7rem"
              :model-value="item.descriptionHtml ?? resolveRichText(undefined, item.description)"
              @edit="(value, group) => updateNewsItem(index, 'descriptionHtml', value, group)"
            />

            <template v-if="directoryMode">
              <div :id="`news-body-${index}`">Полный текст новости</div>
              <RichTextEditor
                v-if="open"
                :aria-labelledby="`news-body-${index}`"
                min-height="12rem"
                :model-value="item.bodyHtml ?? ''"
                @edit="(value, group) => updateNewsItem(index, 'bodyHtml', value, group)"
              />
            </template>

            <details class="aokb-item-group news-attachments">
              <summary class="aokb-item-summary">Категория, время и закрепление</summary>
              <div class="editor-fields">
                <label :for="`news-category-${index}`">Категория</label>
                <input
                  :id="`news-category-${index}`"
                  :value="item.category ?? ''"
                  type="text"
                  @input="updateNewsItem(index, 'category', $event.target.value)"
                />

                <label :for="'news-time-' + index">Время публикации</label>
                <input
                  :id="'news-time-' + index"
                  type="time"
                  :value="item.time ?? ''"
                  @input="updateNewsItem(index, 'time', $event.target.value)"
                />

                <label class="pin-option">
                  <input type="checkbox" :checked="item.pinned === true"
                    @change="pinNewsItem(index, $event.target.checked)" />
                  Закрепить как главную новость
                </label>
              </div>
            </details>

            <details class="aokb-item-group news-attachments">
            <summary class="aokb-item-summary">Изображение и ссылка</summary>
            <div class="editor-fields">
            <MediaPicker :source="item.image" :alt="item.title" @select="updateNewsItem(index, 'image', $event.url)" />
            <label :for="`news-image-${index}`">URL изображения</label>
            <input
              :id="`news-image-${index}`"
              :value="item.image ?? ''"
              type="url"
              placeholder="https://example.com/news.jpg"
              @input="updateNewsItem(index, 'image', $event.target.value)"
            />
            <label :for="`news-image-fit-${index}`">Отображение обложки</label>
            <select :id="`news-image-fit-${index}`" :value="item.imageFit === 'cover' ? 'cover' : 'contain'"
              @change="updateNewsItem(index, 'imageFit', $event.target.value)">
              <option value="cover">Заполнить обложку с кадрированием</option>
              <option value="contain">Показать целиком</option>
            </select>
            <img
              v-if="item.image"
              class="employee-editor-image"
              :src="item.image"
              :alt="item.title || 'Предпросмотр новости'"
              :class="{ 'image-cover': item.imageFit === 'cover' }"
            />

            <LinkPicker label="Ссылка на новость (необязательно)" :model-value="item.linkUrl ?? ''"
              @update:model-value="updateNewsItem(index, 'linkUrl', $event)" />
            </div>
            </details>
          </template>
        </CollectionEditor>

        <details v-if="!directoryMode" class="aokb-item-group news-attachments">
          <summary class="aokb-item-summary">Настройки блока новостей</summary>
          <div class="editor-fields">
            <label for="news-title">Заголовок раздела</label>
            <input
              id="news-title"
              :value="settings.title ?? ''"
              type="text"
              @input="updateSetting('title', $event.target.value)"
            />
    
            <details class="aokb-item-group" @toggle="introOpen = $event.target.open">
              <summary class="aokb-item-summary">Вступление раздела</summary>
              <RichTextEditor
                v-if="introOpen"
                aria-label="Описание раздела"
                min-height="7rem"
                :model-value="settings.descriptionHtml ?? resolveRichText(undefined, settings.description)"
                @edit="(value, group) => updateSetting('descriptionHtml', value, group)"
              />
            </details>
    
            <LinkPicker label="Ссылка на все новости" :model-value="settings.archiveUrl || localNewsArchive"
              @update:model-value="updateSetting('archiveUrl', $event)" />
          </div>
        </details>
      </div>


</template>
<style scoped>
.news-order-hint { margin: 0; color: var(--aokb-muted); font-size: 12px; }
.editor-fields { display:flex; flex-direction:column; gap:12px; min-width:0; }
.editor-fields > *, .news-attachments { min-width:0; max-width:100%; box-sizing:border-box; }
label { color:var(--aokb-ink); font-size:13px; font-weight:600; }
input, textarea, select { box-sizing:border-box; width:100%; min-width:0; padding:10px; border:1px solid var(--aokb-control-border); border-radius:6px; color:var(--aokb-ink); background:#fff; font:inherit; }
textarea { resize:vertical; }
.news-attachments .editor-fields { padding: 8px; }
.employee-editor-image {
  display: block;
  width: 100%;
  height: auto;
  aspect-ratio: 16 / 10;
  object-fit: contain;
  object-position: center;
  background: #f4f5f7;
  border-radius: 6px;
}
.employee-editor-image.image-cover { object-fit: cover; }
.pin-option { display: flex; align-items: center; gap: 8px; }
.pin-option input { width: auto; margin: 0; }
.news-directory-fields{gap:10px}
.news-directory-fields :deep(.collection-editor){gap:8px}
.news-directory-fields :deep(.collection-editor > h3){margin:0;font-size:17px;line-height:1.3}
.news-directory-fields :deep(.collection-editor > .aokb-item-group){margin:0;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);background:var(--editor-surface);overflow:hidden}
.news-directory-fields :deep(.collection-editor > .aokb-item-group > summary){padding:11px 14px;font-size:14px;font-weight:600;line-height:1.4;cursor:pointer;background:var(--editor-surface)}
.news-directory-fields :deep(.collection-editor > .aokb-item-group[open] > summary){border-bottom:1px solid var(--editor-border);background:var(--editor-canvas)}
.news-directory-fields :deep(.collection-editor .aokb-item-body){display:grid;gap:8px;padding:14px}
.news-directory-fields :deep(.collection-editor .aokb-item-body > label){margin:3px 0 0}
.news-directory-fields :deep(.collection-editor .aokb-item-body > input){min-height:38px}
.news-directory-fields :deep(.collection-editor .aokb-item-body > .news-attachments){margin:4px 0;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm)}
.news-directory-fields :deep(.collection-editor .aokb-item-body > .news-attachments > summary){padding:10px 12px;font-size:13px;font-weight:600;cursor:pointer}
.news-directory-fields .news-attachments .editor-fields{padding:10px 12px;gap:8px}
.news-directory-fields .employee-editor-image{max-height:300px;aspect-ratio:16/9}
.news-directory-fields :deep(.collection-add){margin-top:4px}
</style>
