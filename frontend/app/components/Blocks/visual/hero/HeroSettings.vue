<script setup>
import { computed, onBeforeUnmount } from 'vue'
import CollectionEditor from '../../../builder/settings/CollectionEditor.vue'
import { useSettingsCollection } from '../../../../composables/useSettingsCollection.js'
import RichTextEditor from '~/components/ui/RichTextEditor.vue'
import LinkPicker from '~/components/ui/LinkPicker.vue'
import { resolveRichText } from '~/utils/sanitize'
const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
function updateSetting(key, value, group) { emit('update-setting', key, value, group) }
const items = computed(() => props.settings.slides ?? [])
const minimum = 1
const slides = useSettingsCollection(
  () => items.value,
  (value, group) => updateSetting('slides', value, group),
  () => ({
    id: 'hero-slide-' + Date.now() + '-' + Math.random().toString(36).slice(2, 7),
    title: 'Новый слайд', description: 'Описание слайда', mediaUrl: '',
    mediaType: 'image', showButton: false, buttonText: 'Подробнее', buttonUrl: '',
  }),
  { minimum },
)
const updateSlide = slides.update
const pendingReads = new Map()
onBeforeUnmount(() => pendingReads.clear())

function uploadHeroMedia(index, event) {
  const input = event.target
  const file = input.files?.[0]

  const source = items.value[index]
  if (!file || !source) return

  const isImage = file.type.startsWith('image/')
  const isVideo = file.type.startsWith('video/')

  if (!isImage && !isVideo) {
    alert('Выберите изображение или видеофайл.')
    input.value = ''
    return
  }

  if (file.size > 2 * 1024 * 1024) {
    alert(
      'Файл больше 2 МБ. Разместите его на сервере ' +
      'и укажите URL в настройках слайда.',
    )
    input.value = ''
    return
  }

  const identity = source.id ?? source
  const reader = new FileReader()
  const originalUrl = source.mediaUrl
  const originalType = source.mediaType
  pendingReads.set(identity, reader)

  reader.onload = () => {
    if (pendingReads.get(identity) !== reader) return
    pendingReads.delete(identity)
    if (typeof reader.result !== 'string') {
      alert('Не удалось прочитать файл.')
      return
    }
    const next = [...items.value]
    const target = next.findIndex(slide => (slide.id ?? slide) === identity)
    if (target < 0 || next[target].mediaUrl !== originalUrl || next[target].mediaType !== originalType) return
    next[target] = { ...next[target], mediaUrl: reader.result, mediaType: isVideo ? 'video' : 'image' }
    updateSetting('slides', next)
  }

  reader.onerror = () => {
    if (pendingReads.get(identity) !== reader) return
    pendingReads.delete(identity)
    alert('Не удалось прочитать файл.')
    input.value = ''
  }

  reader.readAsDataURL(file)
}
</script>

<template>
      <div class="hero-editor">
        <p class="settings-description">
          Настройте слайды главного баннера.
        </p>

        <CollectionEditor title="Слайды" :items="items" :minimum="minimum"
          :item-title="(slide, index) => 'Слайд ' + (index + 1) + ' · ' + (slide.title || 'Без названия')"
          add-label="Добавить слайд" remove-label="Удалить слайд"
          @add="slides.add" @move="slides.move" @remove="slides.remove">
          <template #default="{ item: slide, index, open }">

          <label :for="`hero-title-${index}`">
            Заголовок
          </label>

          <input
            :id="`hero-title-${index}`"
            :value="slide.title ?? ''"
            type="text"
            placeholder="Заголовок слайда"
            @input="updateSlide(index, 'title', $event.target.value)"
          />

          <div :id="`hero-description-${index}`">Описание</div>
          <RichTextEditor v-if="open" data-typography="contrast"
            :aria-labelledby="`hero-description-${index}`" compact
            min-height="6rem" placeholder="Описание слайда"
            :model-value="slide.descriptionHtml ?? resolveRichText(undefined, slide.description)"
            @edit="(value, group) => updateSlide(index, 'descriptionHtml', value, group)"
          />

          <label :for="`hero-media-${index}`">
            Загрузить изображение или видео
          </label>

          <input
            :id="`hero-media-${index}`"
            type="file"
            accept="image/*,video/*"
            @click="$event.target.value = ''"
            @change="uploadHeroMedia(index, $event)"
          />

          <label :for="`hero-media-url-${index}`">
            URL медиафайла
          </label>

          <input
            :id="`hero-media-url-${index}`"
            :value="slide.mediaUrl ?? ''"
            type="url"
            placeholder="/images/banner.jpg или URL видео"
            @input="updateSlide(index, 'mediaUrl', $event.target.value)"
          />

          <label :for="`hero-media-type-${index}`">
            Тип медиафайла
          </label>

          <select
            :id="`hero-media-type-${index}`"
            :value="slide.mediaType ?? 'image'"
            @change="updateSlide(index, 'mediaType', $event.target.value)"
          >
            <option value="image">Изображение</option>
            <option value="video">Видео</option>
          </select>

          <label class="hero-toggle">
            <input
              type="checkbox"
              :checked="slide.showButton === true"
              @change="updateSlide(index, 'showButton', $event.target.checked)"
            />
            Показывать кнопку «Подробнее»
          </label>

          <template v-if="slide.showButton">
            <label :for="`hero-button-text-${index}`">
              Текст кнопки
            </label>

            <input
              :id="`hero-button-text-${index}`"
              :value="slide.buttonText ?? 'Подробнее'"
              type="text"
              placeholder="Подробнее"
              @input="updateSlide(index, 'buttonText', $event.target.value)"
            />

            <LinkPicker label="Ссылка кнопки" :model-value="slide.buttonUrl ?? ''"
              @update:model-value="updateSlide(index, 'buttonUrl', $event)" />
          </template>
          </template>
        </CollectionEditor>

        <hr />
        <h3 class="aokb-settings-group-title">Дополнительные настройки</h3>

        <label class="hero-toggle">
          <input
            type="checkbox"
            :checked="settings.autoplay !== false"
            @change="updateSetting('autoplay', $event.target.checked)"
          />
          Автоматическое переключение слайдов
        </label>

        <label for="hero-interval">
          Интервал переключения (секунды)
        </label>

        <input
          id="hero-interval"
          type="number"
          min="1"
          max="120"
          :value="settings.intervalSeconds ?? 5"
          @change="
            updateSetting(
              'intervalSeconds',
              Math.max(1, Number($event.target.value) || 5)
            )
          "
        />
      </div>
</template>

<style scoped>
label { color: var(--aokb-ink); font-size: 13px; font-weight: 600; }
input, textarea, select { padding: 10px; border: 1px solid var(--aokb-control-border); border-radius: 6px; color: var(--aokb-ink); background: #fff; font: inherit; }
button { font: inherit; }
.hero-editor {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.hero-editor label {
  margin-top: 4px;
  font-size: 12px;
  font-weight: 600;
}

.hero-editor input:not([type="checkbox"]),
.hero-editor textarea,
.hero-editor select {
  box-sizing: border-box;
  width: 100%;
  min-width: 0;
}

.hero-editor input[type="file"] {
  font-size: 12px;
}

.hero-toggle {
  display: flex;
  align-items: center;
  gap: 8px;
  line-height: 1.5;
}

.hero-toggle input {
  flex-shrink: 0;
}

.settings-description {
  color: var(--aokb-muted);
  font-size: 12px;
  line-height: 1.5;
}
</style>
