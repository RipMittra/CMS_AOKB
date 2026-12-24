<script setup>
import { apiRequest } from '../../../../api/index.js'
import { useConfirmDialog } from '../../../../composables/useConfirmDialog.js'

const { ask } = useConfirmDialog()

const filters = [
  { value: 'pending', label: 'На проверке' },
  { value: 'published', label: 'Опубликованные' },
  { value: 'closed', label: 'Отклонённые и снятые' },
]
const actions = {
  publish: { label: 'Опубликовать', question: 'Опубликовать имя, оценку и текст этого отзыва?', message: 'Отзыв появился на публичной странице «Отзывы».' },
  reject: { label: 'Отклонить', question: 'Отклонить этот отзыв?', message: 'Отзыв отклонён.' },
  withdraw: { label: 'Снять с публикации', question: 'Снять этот отзыв с сайта?', message: 'Отзыв скрыт с сайта.' },
}
const status = ref('pending')
const items = ref([])
const next = ref(null)
const busy = ref(true)
const error = ref('')
const notice = ref('')
const dateFormat = new Intl.DateTimeFormat('ru-RU', { dateStyle: 'medium' })
const placement = ref(null)
const policy = ref(null)
const publicSettings = ref(null)
const setup = ref(null)
const setupBusy = ref(false)
const setupError = ref('')
const setupNotice = ref('')

async function loadSettings() {
  setupBusy.value = true
  setupError.value = ''
  try {
    const [admin, current] = await Promise.all([
      apiRequest('/cms/reviews/settings/'),
      apiRequest('/public/reviews/settings/'),
    ])
    setup.value = admin
    placement.value = admin.placement
    policy.value = admin.policy
    publicSettings.value = current
  } catch (failure) {
    setupError.value = failure.message
  } finally {
    setupBusy.value = false
  }
}

async function saveSettings() {
  if (setupBusy.value) return
  setupBusy.value = true
  setupError.value = ''
  setupNotice.value = ''
  try {
    publicSettings.value = await apiRequest('/cms/reviews/settings/', {
      method: 'POST',
      body: JSON.stringify({ placement: placement.value, policy: policy.value }),
    })
    setupNotice.value = 'Настройки применены на сайте.'
  } catch (failure) {
    setupError.value = failure.message
  } finally {
    setupBusy.value = false
  }
}

async function fetchPage(before) {
  const query = new URLSearchParams({ status: status.value })
  if (before) query.set('before', before)
  const page = await apiRequest('/cms/reviews/?' + query)
  items.value = before ? [...items.value, ...page.items] : page.items
  next.value = page.next
}

async function load(before = null) {
  busy.value = true
  notice.value = ''
  error.value = ''
  if (!before) {
    items.value = []
    next.value = null
  }
  try {
    await fetchPage(before)
  } catch (failure) {
    error.value = failure.message
  } finally {
    busy.value = false
  }
}

async function moderate(review, action) {
  if (busy.value) return
  busy.value = true
  notice.value = ''
  error.value = ''
  try {
    if (!await ask(actions[action].question)) return
    await apiRequest(`/cms/reviews/${review.id}/moderate/`, {
      method: 'POST',
      body: JSON.stringify({ action }),
    })
    items.value = items.value.filter(item => item.id !== review.id)
    notice.value = actions[action].message
  } catch (failure) {
    error.value = failure.message
  } finally {
    busy.value = false
  }
}

onMounted(() => {
  load()
  loadSettings()
})
</script>

<template>
  <section class="review-moderation">
    <h1>Отзывы посетителей</h1>
    <p>Проверьте имя и текст перед публикацией. Контакт для обратной связи виден только в CMS.</p>
    <details class="review-card">
      <summary>Размещение и политика</summary>
      <p v-if="publicSettings">Форма и список сейчас на странице <a :href="publicSettings.placement">{{ publicSettings.placement }}</a>.</p>
      <p v-if="publicSettings && !publicSettings.policy">Опубликуйте страницу политики обработки персональных данных, чтобы открыть приём отзывов.</p>
      <form v-if="setup" class="review-settings" @submit.prevent="saveSettings">
        <label>Страница с отзывами
          <select v-model="placement" :disabled="setupBusy">
            <option :value="null">Отдельная страница «Отзывы»</option>
            <option v-for="page in setup.pages" :key="page.page_id" :value="page.page_id">{{ page.title }} ({{ page.path }})</option>
          </select>
        </label>
        <label>Страница политики обработки персональных данных
          <select v-model="policy" :disabled="setupBusy">
            <option :value="null">Опубликованная страница /policy/</option>
            <option v-for="page in setup.pages" :key="page.page_id" :value="page.page_id">{{ page.title }} ({{ page.path }})</option>
          </select>
        </label>
        <button class="editor-button" type="submit" :disabled="setupBusy">Применить на сайте</button>
      </form>
      <p v-if="setupNotice" role="status">{{ setupNotice }}</p>
      <p v-if="setupError" role="alert">{{ setupError }}</p>
      <button v-if="!setup && setupError" class="editor-button" type="button" :disabled="setupBusy" @click="loadSettings">Повторить загрузку настроек</button>
    </details>
    <div class="review-tools">
      <label>Статус <select v-model="status" :disabled="busy" @change="load()">
        <option v-for="filter in filters" :key="filter.value" :value="filter.value">{{ filter.label }}</option>
      </select></label>
      <button class="editor-button" type="button" :disabled="busy" @click="load()">Обновить список</button>
    </div>
    <p v-if="busy" role="status">Выполняем запрос…</p>
    <p v-if="notice" role="status">{{ notice }}</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="!busy && !error && !items.length && !next">Отзывов с этим статусом пока нет.</p>
    <article v-for="review in items" :key="review.id" class="review-card">
      <h2>{{ review.name }}</h2>
      <p>Получен <time :datetime="review.submitted_at">{{ dateFormat.format(new Date(review.submitted_at)) }}</time></p>
      <p v-if="review.rating">Оценка {{ review.rating }} из 5</p>
      <p v-if="review.contact"><strong>Контакт для обратной связи</strong> {{ review.contact }}</p>
      <p class="review-text">{{ review.text }}</p>
      <div v-if="status === 'pending'" class="review-tools">
        <button class="editor-button editor-button--primary" :disabled="busy" type="button" @click="moderate(review, 'publish')">{{ actions.publish.label }}</button>
        <button class="editor-button" :disabled="busy" type="button" @click="moderate(review, 'reject')">{{ actions.reject.label }}</button>
      </div>
      <button v-else-if="status === 'published'" class="editor-button" :disabled="busy" type="button" @click="moderate(review, 'withdraw')">{{ actions.withdraw.label }}</button>
    </article>
    <button v-if="next" class="editor-button" type="button" :disabled="busy" @click="load(next)">Показать ещё</button>
  </section>
</template>

<style scoped>
.review-moderation {
  box-sizing: border-box;
  padding: 24px;
  max-width: 1020px;
  min-width: 0;
  color: var(--editor-ink);
  font-size: 14px;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.review-moderation h1 {
  font-size: 26px;
  line-height: 1.25;
  font-weight: 700;
  margin: 0 0 8px;
}

.review-moderation > p {
  margin: 0 0 16px;
  color: var(--editor-ink-soft);
}

@media (max-width: 700px) {
  .review-moderation {
    padding: 16px;
  }
}
.review-tools { display: flex; gap: .75rem; align-items: center; flex-wrap: wrap; }
.review-tools select { padding: .5rem; border: 1px solid var(--editor-border); border-radius: var(--editor-radius-sm); }
.review-card { padding: 1rem; margin-block: 1rem; border: 1px solid var(--editor-border); border-radius: var(--editor-radius-md); }
.review-text { white-space: pre-wrap; }
.review-settings, .review-settings label { display: grid; gap: .5rem; min-width: 0; }
.review-settings select { max-width: 100%; padding: .5rem; border: 1px solid var(--editor-border); border-radius: var(--editor-radius-sm); }
.review-settings button { justify-self: start; }
</style>
