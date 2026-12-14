
<script setup>
import { computed, ref, onBeforeUnmount } from 'vue'
import { listDocuments, uploadDocument } from '../../../api/media.js'
import { safeTileUrl } from '../../../shared/blocks/infoTiles.js'
import CollectionItemActions from '../../builder/settings/CollectionItemActions.vue'

const props = defineProps({
  settings: { type: Object, required: true }
})

const emit = defineEmits(['update-setting'])

const items = computed(() =>
  Array.isArray(props.settings.items)
    ? props.settings.items
    : []
)

const full = computed(() => items.value.length >= 100)

const fileInput = ref(null)
const libraryOpen = ref(false)
const library = ref(null)
const more = ref(false)
const busy = ref('')
const error = ref('')
const notice = ref('')

let active = true

onBeforeUnmount(() => {
  active = false
})

// Локальные ключи карточек.
// Дополнительные поля не сохраняются в JSON страницы.
const rows = computed(() => {
  const counts = new Map()

  return items.value.map((item, index) => {
    const url = String(item.url ?? '')
    const occurrence = (counts.get(url) ?? 0) + 1

    counts.set(url, occurrence)

    return {
      item,
      index,
      key: JSON.stringify([url, occurrence])
    }
  })
})

// Обновление списка документов
function write(next) {
  if (active) {
    emit('update-setting', 'items', next)
  }
}

// Проверка наличия документа в блоке
function hasAsset(asset) {
  const url = safeTileUrl(asset?.url)

  return Boolean(
    url &&
    items.value.some(
      item => safeTileUrl(item.url) === url
    )
  )
}

// Добавление документа
function add(asset) {
  if (!active || full.value || hasAsset(asset)) {
    return false
  }

  const url = safeTileUrl(asset?.url)

  if (!url || url.length > 2048) {
    throw new Error('Некорректная ссылка на документ.')
  }

  const title = String(
    asset.original_name || 'Документ PDF'
  ).slice(0, 300)

  write([
    ...items.value,
    { title, url }
  ])

  notice.value = `Документ добавлен: ${title}`

  return true
}

// Прикрепление файла из медиатеки
function attach(asset) {
  error.value = ''
  notice.value = ''

  try {
    add(asset)
  } catch (failure) {
    error.value = failure.message
  }
}

// Редактирование названия
function editTitle(index, title) {
  write(
    items.value.map((item, i) =>
      i === index
        ? { ...item, title }
        : item
    )
  )
}

// Изменение порядка документов
function moveDocument(index, direction) {
  const target = index + direction

  if (
    target < 0 ||
    target >= items.value.length ||
    !items.value[index]
  ) {
    return
  }

  const next = [...items.value]
  const [item] = next.splice(index, 1)

  next.splice(target, 0, item)

  write(next)
}

// Удаление документа из блока
function removeDocument(index) {
  write(
    items.value.filter((_, i) => i !== index)
  )

  notice.value =
    'Документ убран из блока. Файл в медиатеке сохранён.'
}

// Выполнение асинхронных операций
async function perform(kind, action) {
  if (busy.value) return

  busy.value = kind
  error.value = ''
  notice.value = ''

  try {
    await action()
  } catch (failure) {
    if (active) {
      error.value =
        failure?.message ||
        'Не удалось выполнить действие.'
    }
  } finally {
    if (active) {
      busy.value = ''
    }
  }
}

// Загрузка списка документов из медиатеки
function loadLibrary(append = false) {
  return perform('library', async () => {
    const previous = append
      ? library.value ?? []
      : []

    const result = await listDocuments(
      previous.length
    )

    if (!active) return

    library.value = [
      ...previous,
      ...result.results
    ]

    more.value = Boolean(result.next)
  })
}

// Открытие и закрытие медиатеки
function toggleLibrary() {
  libraryOpen.value = !libraryOpen.value

  if (
    libraryOpen.value &&
    library.value === null
  ) {
    loadLibrary()
  }
}

// Загрузка файла с компьютера
async function upload(event) {
  const input = event.target
  const file = input.files?.[0]

  input.value = ''

  if (!file || full.value || busy.value) {
    return
  }

  error.value = ''
  notice.value = ''

  if (!/\.pdf$/i.test(file.name)) {
    error.value = 'Выберите файл в формате PDF.'
    return
  }

  if (file.size > 20 * 1024 * 1024) {
    error.value =
      'Размер PDF не должен превышать 20 МБ.'
    return
  }

  await perform('upload', async () => {
    const asset = await uploadDocument(file)

    if (!active) return

    library.value = null
    more.value = false
    libraryOpen.value = false

    if (!add(asset)) {
      notice.value =
        'Файл загружен в медиатеку, но не прикреплён к блоку.'
    }
  })
}

// Преобразование размера файла
function formatSize(bytes) {
  const size = Number(bytes)

  if (!Number.isFinite(size) || size <= 0) {
    return ''
  }

  return size >= 1024 * 1024
    ? `${(size / (1024 * 1024)).toLocaleString(
        'ru-RU',
        { maximumFractionDigits: 1 }
      )} МБ`
    : `${Math.max(1, Math.round(size / 1024))} КБ`
}
</script>

<template>
  <div class="editor-fields document-settings">

    <!-- Заголовок блока -->
    <label class="document-field">
      Заголовок блока

      <input
        :value="settings.title ?? ''"
        maxlength="300"
        placeholder="Например, Документы"
        @input="emit(
          'update-setting',
          'title',
          $event.target.value
        )"
      />
    </label>

    <!-- Прикреплённые документы -->
    <section class="document-section">

      <div class="document-section-header">
        <strong>Прикреплённые документы</strong>

        <small>
          {{ items.length }} / 100
        </small>
      </div>

      <p
        v-if="!items.length"
        class="document-empty"
      >
        В блоке пока нет документов.
        Добавьте первый PDF ниже.
      </p>

      <details
        v-for="row in rows"
        :key="row.key"
        class="aokb-item-group"
      >
        <summary class="aokb-item-summary">

          <span class="document-summary">
            <UIcon
              name="i-tabler-file-text"
              :size="20"
              mode="svg"
              aria-hidden="true"
            />

            <span class="document-summary-text">
              <span>
                {{ row.item.title || 'Без названия' }}
              </span>

              <small>
                Документ {{ row.index + 1 }}
              </small>
            </span>
          </span>

        </summary>

        <div class="aokb-item-body">

          <label class="document-field">
            Название на сайте

            <input
              :value="row.item.title"
              maxlength="300"
              @input="editTitle(
                row.index,
                $event.target.value
              )"
            />
          </label>

          <a
            v-if="safeTileUrl(row.item.url)"
            :href="safeTileUrl(row.item.url)"
            target="_blank"
            rel="noopener noreferrer"
            class="editor-button document-open"
          >
            <UIcon
              name="i-tabler-external-link"
              :size="16"
              mode="svg"
              aria-hidden="true"
            />

            Открыть документ
          </a>

          <CollectionItemActions
            :index="row.index"
            :count="items.length"
            remove-label="Убрать из блока"
            @move="moveDocument(row.index, $event)"
            @remove="removeDocument(row.index)"
          />

          <small>
            Файл при этом не удаляется из медиатеки.
          </small>

        </div>
      </details>

    </section>

    <!-- Добавление документа -->
    <section class="document-add">

      <strong>Добавить документ</strong>

      <input
        ref="fileInput"
        type="file"
        accept="application/pdf,.pdf"
        hidden
        :disabled="Boolean(busy) || full"
        @change="upload"
      />

      <!-- Загрузка с компьютера -->
      <button
        type="button"
        class="editor-button document-upload"
        :disabled="Boolean(busy) || full"
        @click="fileInput?.click()"
      >
        <UIcon
          name="i-tabler-upload"
          :size="24"
          mode="svg"
          aria-hidden="true"
        />

        <span>
          {{
            busy === 'upload'
              ? 'Загрузка PDF…'
              : 'Загрузить с компьютера'
          }}
        </span>

        <small>PDF, не более 20 МБ</small>
      </button>

      <!-- Открытие медиатеки -->
      <button
        type="button"
        class="editor-button document-library-toggle"
        :disabled="Boolean(busy) || full"
        :aria-expanded="libraryOpen"
        @click="toggleLibrary"
      >
        <UIcon
          name="i-tabler-folder"
          :size="18"
          mode="svg"
          aria-hidden="true"
        />

        {{
          libraryOpen
            ? 'Свернуть медиатеку'
            : 'Выбрать из медиатеки'
        }}
      </button>

      <small v-if="full">
        Достигнут предел: 100 документов в блоке.
      </small>

      <small v-else>
        Загруженный файл автоматически
        прикрепляется к блоку.
      </small>

      <!-- Содержимое медиатеки -->
      <div
        v-if="libraryOpen"
        class="document-library"
      >

        <div class="document-section-header">

          <strong>Медиатека PDF</strong>

          <button
            type="button"
            class="editor-button editor-button--compact"
            :disabled="Boolean(busy)"
            @click="loadLibrary()"
          >
            Обновить
          </button>

        </div>

        <p
          v-if="library && !library.length"
          class="document-empty"
        >
          В медиатеке пока нет PDF.
        </p>

        <div
          v-for="asset in library ?? []"
          :key="asset.id"
          class="document-library-row"
        >

          <span class="document-library-name">

            <span>
              {{ asset.original_name }}
            </span>

            <small>
              PDF

              <span v-if="formatSize(asset.size)">
                · {{ formatSize(asset.size) }}
              </span>
            </small>

          </span>

          <button
            type="button"
            class="editor-button editor-button--compact"
            :disabled="
              Boolean(busy) ||
              full ||
              hasAsset(asset)
            "
            :aria-label="
              hasAsset(asset)
                ? `Уже добавлен: ${asset.original_name}`
                : `Добавить: ${asset.original_name}`
            "
            @click="attach(asset)"
          >
            {{
              hasAsset(asset)
                ? 'Добавлен'
                : 'Добавить'
            }}
          </button>

        </div>

        <button
          v-if="more"
          type="button"
          class="editor-button"
          :disabled="Boolean(busy)"
          @click="loadLibrary(true)"
        >
          Показать ещё документы
        </button>

      </div>

      <!-- Состояние загрузки -->
      <p
        v-if="busy"
        class="document-message"
        role="status"
      >
        {{
          busy === 'upload'
            ? 'Загрузка файла…'
            : 'Загрузка медиатеки…'
        }}
      </p>

      <!-- Сообщения об ошибках -->
      <p
        v-if="error"
        class="document-message document-error"
        role="alert"
      >
        {{ error }}
      </p>

      <!-- Уведомления -->
      <p
        v-if="notice"
        class="document-message"
        role="status"
      >
        {{ notice }}
      </p>

    </section>

    <small>
      Сохраните и опубликуйте страницу,
      чтобы изменения появились на сайте.
    </small>

  </div>
</template>

<style scoped>
.document-settings,
.document-section,
.document-add,
.document-library,
.document-field {
  display: grid;
  gap: 10px;
  min-width: 0;
}

.document-settings {
  gap: 16px;
}

.document-field {
  gap: 6px;
}

.document-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.document-section-header strong,
.document-add > strong {
  font-size: 13px;
}

.document-settings small {
  color: var(--editor-ink-soft, #5f6b79);
  font-size: 11px;
  line-height: 1.45;
  font-weight: 400;
}

/* Карточки прикреплённых документов */

.document-summary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  vertical-align: middle;
  max-width: 90%;
}

.document-summary > svg {
  flex-shrink: 0;
  color: var(--brand-orange-dark);
}

.document-summary-text,
.document-library-name {
  display: grid;
  gap: 3px;
  min-width: 0;
  overflow-wrap: anywhere;
}

/* Область добавления документов */

.document-add {
  padding: 12px;
  border: 1px solid var(--editor-border);
  border-radius: var(--editor-radius-md);
  background: var(--editor-canvas);
}

.document-settings .document-upload {
  display: flex;
  flex-direction: column;
  width: 100%;
  gap: 6px;
  padding: 14px 8px;
  border: 1px dashed var(--editor-accent);
  background: var(--editor-surface);
  text-align: center;
}

.document-upload > svg {
  color: var(--brand-orange-dark);
}

.document-settings .document-upload:hover:not(:disabled) {
  background: var(--editor-selected);
}

.document-library-toggle,
.document-open {
  width: 100%;
}

/* Медиатека */

.document-library {
  border-top: 1px solid var(--editor-border);
  padding-top: 10px;
}

.document-library-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 9px;
  border: 1px solid var(--editor-border);
  border-radius: var(--editor-radius-sm);
  background: var(--editor-surface);
  font-size: 12px;
}

.document-library-name {
  flex: 1 1 110px;
}

.document-library-row button {
  flex-shrink: 0;
}

/* Уведомления */

.document-empty,
.document-message {
  margin: 0;
  font-size: 12px;
  line-height: 1.5;
  color: var(--editor-ink-soft);
  overflow-wrap: anywhere;
}

.document-error {
  color: var(--editor-danger);
}
</style>