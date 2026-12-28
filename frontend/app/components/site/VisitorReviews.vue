<script setup>
import { apiRequest } from '../../api/index.js'
import { toEditorBlocks } from '../../shared/pageDocument.js'
import PageRenderer from '../rendering/PageRenderer.vue'

const props = defineProps({ embedded: Boolean, policy: Object })
const formOpen = ref(false)
const nameField = ref(null)
const name = ref('')
const rating = ref('')
const body = ref('')
const contact = ref('')
const consent = ref(false)
const acceptedPolicy = ref('')
const policyDialog = ref(null)
const policyScroll = ref(null)
const policyBlocks = ref([])
const policyLoading = ref(false)
const policyError = ref('')
const policyEnd = ref(false)
const sending = ref(false)
const sent = ref('')
const submitError = ref('')
const items = ref([])
const next = ref(null)
const loading = ref(true)
const listError = ref('')
const dateFormat = new Intl.DateTimeFormat('ru-RU', { dateStyle: 'long' })

async function load(before = null) {
  loading.value = true
  listError.value = ''
  try {
    const page = await apiRequest('/public/reviews/' + (before ? '?before=' + before : ''))
    items.value = before ? [...items.value, ...page.items] : page.items
    next.value = page.next
  } catch {
    listError.value = 'Не удалось загрузить отзывы.'
  } finally {
    loading.value = false
  }
}

onMounted(() => load())

function updatePolicyEnd() {
  const region = policyScroll.value
  policyEnd.value = !!region && region.scrollTop + region.clientHeight >= region.scrollHeight - 2
}

async function openPolicy() {
  if (!props.policy || policyLoading.value) return
  policyDialog.value.showModal()
  policyEnd.value = false
  policyError.value = ''
  policyBlocks.value = []
  policyLoading.value = true
  try {
    const policy = await $fetch('/_cms-public/page', { query: { path: props.policy.path } })
    if (`${policy.id}:${policy.publication_version}` !== props.policy.reference) {
      policyError.value = 'Политика обновилась. Перезагрузите страницу и откройте её снова.'
      return
    }
    policyBlocks.value = toEditorBlocks(policy.content)
  } catch {
    policyError.value = 'Не удалось открыть политику. Закройте окно и попробуйте ещё раз.'
  } finally {
    policyLoading.value = false
    await nextTick()
    if (policyScroll.value) policyScroll.value.scrollTop = 0
    updatePolicyEnd()
  }
}

function acceptPolicy() {
  if (!policyEnd.value || !policyBlocks.value.length || !props.policy) return
  consent.value = true
  acceptedPolicy.value = props.policy.reference
  policyDialog.value.close()
}

function toggleConsent() {
  if (consent.value) {
    consent.value = false
    acceptedPolicy.value = ''
  } else {
    openPolicy()
  }
}

async function toggleForm() {
  formOpen.value = !formOpen.value
  if (formOpen.value) {
    await nextTick()
    nameField.value?.focus()
  }
}

async function submit() {
  if (sending.value || !consent.value) return
  sending.value = true
  sent.value = ''
  submitError.value = ''
  try {
    const result = await apiRequest('/public/reviews/', {
      method: 'POST',
      body: JSON.stringify({
        name: name.value, rating: rating.value, text: body.value,
        contact: contact.value, consent: consent.value, policy_reference: acceptedPolicy.value,
      }),
    })
    sent.value = result.message
    name.value = ''
    rating.value = ''
    body.value = ''
    contact.value = ''
    consent.value = false
    acceptedPolicy.value = ''
  } catch (error) {
    if (error.status === 429) submitError.value = 'Слишком много попыток. Попробуйте через минуту.'
    else if (['validation_error', 'policy_unavailable', 'policy_changed'].includes(error.code)) submitError.value = error.message
    else submitError.value = 'Не удалось отправить отзыв. Попробуйте ещё раз.'
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <section id="reviews" class="container visitor-reviews" aria-labelledby="visitor-reviews-title">
    <component :is="embedded ? 'h2' : 'h1'" id="visitor-reviews-title">Отзывы</component>
    <NuxtLink v-if="!embedded" class="review-back" to="/about/">← О больнице</NuxtLink>
    <p>Отзывы появляются на сайте после проверки сотрудником больницы.</p>
    <button class="review-primary" type="button" aria-controls="visitor-review-form" :aria-expanded="formOpen" :disabled="sending || !policy" @click="toggleForm">
      {{ formOpen ? 'Свернуть форму' : 'Оставить отзыв' }}
    </button>
    <p v-if="!policy">Приём отзывов недоступен до публикации политики обработки персональных данных.</p>
    <form v-show="formOpen" id="visitor-review-form" class="review-form" @submit.prevent="submit">
      <h2>Новый отзыв</h2>
      <fieldset :disabled="sending">
        <div class="review-fields">
          <label>Имя для публикации <input ref="nameField" v-model.trim="name" required maxlength="80" /></label>
          <label>Оценка
            <select v-model="rating" required>
              <option value="" disabled>Выберите оценку</option>
              <option v-for="score in 5" :key="score" :value="score">{{ score }} из 5</option>
            </select>
          </label>
        </div>
        <label>Текст отзыва
          <textarea v-model.trim="body" required maxlength="3000" rows="5" aria-describedby="review-text-help" />
          <small id="review-text-help">Не указывайте в отзыве сведения о здоровье, контакты и данные других людей.</small>
        </label>
        <label>Контакт для обратной связи
          <input v-model.trim="contact" maxlength="160" aria-describedby="review-contact-help" />
          <small id="review-contact-help">Необязательно. Контакт видят только сотрудники, проверяющие отзывы.</small>
        </label>
        <label class="review-consent">
          <input :checked="consent" type="checkbox" required @click.prevent="toggleConsent" />
          <span>Я согласен на обработку указанных данных и публикацию имени, оценки и текста отзыва.</span>
        </label>
        <button class="policy-link" type="button" @click="openPolicy">Политика обработки персональных данных</button>
        <button class="review-primary" type="submit" :disabled="!consent">{{ sending ? 'Отправляем…' : 'Отправить отзыв' }}</button>
      </fieldset>
      <p v-if="sent" role="status">{{ sent }}</p>
      <p v-if="submitError" role="alert">{{ submitError }}</p>
    </form>
    <dialog ref="policyDialog" class="policy-dialog" aria-labelledby="policy-title">
      <div class="policy-panel">
        <h2 id="policy-title">Политика обработки персональных данных</h2>
        <p v-if="policyLoading" role="status">Загружаем политику…</p>
        <p v-if="policyError" role="alert">{{ policyError }}</p>
        <div v-if="policyBlocks.length" ref="policyScroll" class="policy-scroll" tabindex="0" role="region" aria-label="Текст политики" @scroll="updatePolicyEnd">
          <PageRenderer :blocks="policyBlocks" :navigation-enabled="false" />
        </div>
        <div class="policy-actions">
          <button type="button" autofocus @click="policyDialog.close()">Закрыть</button>
          <button type="button" :disabled="!policyEnd || !policyBlocks.length" @click="acceptPolicy">Я ознакомился и согласен</button>
        </div>
      </div>
    </dialog>
    <article v-for="review in items" :key="review.id" class="review">
      <header>
        <h2>{{ review.name }}</h2>
        <time :datetime="review.moderated_at">{{ dateFormat.format(new Date(review.moderated_at)) }}</time>
      </header>
      <p v-if="review.rating" class="review-rating">
        <span aria-hidden="true">{{ '★'.repeat(review.rating) }}{{ '☆'.repeat(5 - review.rating) }}</span>
        <span class="sr-only">Оценка {{ review.rating }} из 5</span>
      </p>
      <p>{{ review.text }}</p>
    </article>
    <p v-if="loading" role="status">Загружаем отзывы…</p>
    <p v-else-if="!items.length && !listError">Новых опубликованных отзывов пока нет.</p>
    <p v-if="listError" role="alert">{{ listError }}</p>
    <button v-if="next || listError" type="button" :disabled="loading" @click="load(next)">
      {{ listError ? 'Повторить загрузку' : 'Показать ещё отзывы' }}
    </button>
  </section>
</template>

<style scoped>
.visitor-reviews { margin-block: 2rem 3rem; overflow-wrap: anywhere; }
.review-back { display: inline-flex; align-items: center; min-height: 44px; text-decoration: underline; }
.visitor-reviews h1 { margin: 0 0 8px; font-size: clamp(2rem, 4vw, 2.5rem); font-weight: 700; }
.visitor-reviews h2 { font-size: 1.25rem; font-weight: 650; }
.review, .review-form { padding: clamp(1rem, 3vw, 1.75rem); margin: 1.25rem 0; border: 1px solid var(--border-color, #e1e4e9); border-radius: 12px; }
.review header { display: flex; align-items: baseline; flex-wrap: wrap; justify-content: space-between; gap: .5rem 1rem; }
.review p { white-space: pre-wrap; }
.review time { font-size: .9rem; }
.review-rating { color: var(--brand-orange-dark, #a74400); letter-spacing: .12em; }
.review-form { background-color: var(--brand-gray-light, #f4f5f7); }
.review-form h2 { margin-bottom: 1rem; }
.review-fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr)); gap: 1rem; }
fieldset, label { display: grid; gap: .5rem; }
fieldset { gap: 1rem; padding: 0; border: 0; min-width: 0; }
.review-consent { grid-template-columns: auto 1fr; align-items: start; }
input:not([type=checkbox]), select, textarea, button { min-width: 0; border: 1px solid var(--border-color, #dbe0e8); border-radius: 6px; background: var(--brand-white, #fff); padding: .6rem .8rem; font: inherit; }
button { justify-self: start; cursor: pointer; }
.review-primary { margin-block: .75rem; background: var(--brand-orange, #ff6900); color: var(--brand-graphite-dark, #252d37); border-color: transparent; font-weight: 650; }
button:disabled { opacity: .6; cursor: default; }
a { text-decoration: underline; }
.policy-link { padding: 0; border: 0; background: transparent; text-decoration: underline; text-align: start; }
.policy-dialog { width: min(48rem, calc(100% - 2rem)); max-height: calc(100dvh - 2rem); margin: auto; padding: 0; border: 1px solid var(--border-color, #e1e4e9); border-radius: 12px; background: white; color: var(--brand-graphite-dark, #252d37); }
.policy-dialog::backdrop { background: rgb(26 33 43 / 60%); }
.policy-panel { display: grid; grid-template-rows: auto minmax(0, 1fr) auto; gap: 1rem; padding: 1rem; max-height: calc(100dvh - 2rem); }
.policy-scroll { overflow: auto; max-height: 55dvh; border: 1px solid var(--border-color, #e1e4e9); }
.policy-actions { display: flex; gap: .75rem; flex-wrap: wrap; }
</style>
