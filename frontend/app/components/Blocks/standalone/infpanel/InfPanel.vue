<script setup>
import {
  ref,
  computed,
  watch,
  onMounted,
  onBeforeUnmount,
  nextTick,
  useId,
} from 'vue'

const props = defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})

const settings = computed(() => props.settings ?? {})

const demoEmployees = [
  [
    { name: 'Анна Соколова', position: 'Врач-кардиолог', description: 'Диагностика и лечение заболеваний сердечно-сосудистой системы.', demo: true },
    { name: 'Михаил Орлов', position: 'Врач-хирург', description: 'Плановая хирургия и послеоперационное наблюдение.', demo: true },
  ],
  [
    { name: 'Елена Волкова', position: 'Врач-невролог', description: 'Диагностика и лечение заболеваний нервной системы.', demo: true },
    { name: 'Алексей Лебедев', position: 'Врач-терапевт', description: 'Консультации и наблюдение пациентов с хроническими заболеваниями.', demo: true },
  ],
]

const demoCategories = ['Заслуженные врачи РФ', 'Заслуженные врачи АО'].map((name, index) => ({
  id: `demo-honor-${index}`,
  name,
}))

const categories = computed(() => {
  const configured = settings.value.categories
  if (Array.isArray(configured) && configured.length) return configured
  return settings.value.showDemoEmployees ? demoCategories : []
})
const honorIds = computed(() => [...new Set(categories.value.flatMap(category => (category.employees || []).map(employee => /^profile-([1-9][0-9]*)$/.exec(employee.id || '')?.[1]).filter(Boolean)))].join(','))
const { data: honorProfiles } = useFetch('/api/public/employees/resolve/', {
  query: computed(() => ({ ids: honorIds.value })),
  watch: [honorIds],
  immediate: Boolean(honorIds.value),
  retry: 0,
})

const activeCategoryId = ref(null)
const activeEmployeeIndex = ref(0)

// UI state
const isHovered = ref(false)
const isManuallyPaused = ref(false)
const reducedMotion = ref(false)
const photoFailed = ref(false)
const appealImageFailed = ref(false)

// Уникальный префикс ID для aria-controls / aria-labelledby
const instanceId = useId()
const tabId = i => `${instanceId}-tab-${i}`
const panelId = `${instanceId}-panel`

// Комбинированное состояние паузы
const isPaused = computed(() => isHovered.value || isManuallyPaused.value)

const activeCategory = computed(
  () =>
    categories.value.find(c => c.id === activeCategoryId.value) ??
    categories.value[0] ??
    null,
)

const activeCategoryIndex = computed(() => {
  const idx = categories.value.indexOf(activeCategory.value)
  return idx >= 0 ? idx : 0
})

const employees = computed(() => {
  const configured = activeCategory.value?.employees
  if (Array.isArray(configured) && configured.length) return configured.flatMap(employee => {
    if (!/^profile-([1-9][0-9]*)$/.test(employee.id || '')) return [employee]
    const live = honorProfiles.value?.items?.find(profile => profile.id === employee.id)
    return live ? [{ ...live, photo: live.imageUrl }] : []
  })
  if (activeCategory.value && settings.value.showDemoEmployees) {
    return demoEmployees[activeCategoryIndex.value % demoEmployees.length]
  }
  return []
})

// Безопасный (неотрицательный, не переполняющий) индекс сотрудника
const clampedIndex = computed(() => {
  const len = employees.value.length
  return len ? ((activeEmployeeIndex.value % len) + len) % len : 0
})

const activeEmployee = computed(
  () => employees.value[clampedIndex.value] ?? null,
)

const intervalMs = computed(() => {
  const v = Number(settings.value.intervalSeconds)
  return (Number.isFinite(v) && v >= 1 ? v : 5) * 1000
})

const canAutoplay = computed(
  () =>
    employees.value.length > 1 &&
    !isPaused.value &&
    !reducedMotion.value,
)

const appealImage = computed(() => settings.value.appealImage?.trim() || '/images/appeal-image.png')

const isExternalAppeal = computed(() => {
  const url = settings.value.appealUrl
  return typeof url === 'string' && /^(https?:)?\/\//i.test(url.trim())
})

const telHref = computed(() => {
  if (!settings.value.phone) return ''
  const raw = String(settings.value.phone).trim()
  const hasPlus = raw.startsWith('+')
  const digits = raw.replace(/\D/g, '')
  return digits ? `tel:${hasPlus ? '+' : ''}${digits}` : ''
})

let autoplayTimer = null

function stopAutoplay() {
  if (autoplayTimer) {
    clearInterval(autoplayTimer)
    autoplayTimer = null
  }
}

function startAutoplay() {
  stopAutoplay()
  if (!canAutoplay.value) return

  autoplayTimer = setInterval(() => {
    const len = employees.value.length
    activeEmployeeIndex.value = (clampedIndex.value + 1) % len
  }, intervalMs.value)
}

// Перезапустить таймер (после ручного действия — полный интервал заново)
function bumpAutoplay() {
  stopAutoplay()
  startAutoplay()
}

function selectCategory(category) {
  if (!category) return
  if (category.id === activeCategoryId.value) {
    bumpAutoplay()
    return
  }
  activeCategoryId.value = category.id ?? null
  activeEmployeeIndex.value = 0
  bumpAutoplay()
}

// Клавиатурная навигация по табам (Arrow / Home / End)
function onTabKeydown(event, index) {
  if (!['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(event.key)) return
  event.preventDefault()

  const len = categories.value.length
  if (!len) return

  let next
  if (event.key === 'Home') next = 0
  else if (event.key === 'End') next = len - 1
  else if (event.key === 'ArrowRight') next = (index + 1) % len
  else next = (index - 1 + len) % len

  selectCategory(categories.value[next])
  nextTick(() => {
    document.getElementById(tabId(next))?.focus()
  })
}

function previousEmployee() {
  const len = employees.value.length
  if (!len) return
  activeEmployeeIndex.value = (clampedIndex.value - 1 + len) % len
  bumpAutoplay()
}

function nextEmployee() {
  const len = employees.value.length
  if (!len) return
  activeEmployeeIndex.value = (clampedIndex.value + 1) % len
  bumpAutoplay()
}

function togglePause() {
  isManuallyPaused.value = !isManuallyPaused.value
}

// --- Инициализация активной категории
watch(
  categories,
  value => {
    if (!value.some(c => c.id === activeCategoryId.value)) {
      activeCategoryId.value = value[0]?.id ?? null
    }
  },
  { immediate: true, deep: true },
)

// --- Смена категории
watch(activeCategoryId, () => {
  activeEmployeeIndex.value = 0
  bumpAutoplay()
})

// --- Изменение количества сотрудников (а не любая правка)
watch(
  () => employees.value.length,
  () => {
    if (!employees.value.length) activeEmployeeIndex.value = 0
    else if (clampedIndex.value !== activeEmployeeIndex.value)
      activeEmployeeIndex.value = clampedIndex.value
    bumpAutoplay()
  },
)

watch(intervalMs, bumpAutoplay)
watch(canAutoplay, bumpAutoplay)

watch(activeEmployee, () => (photoFailed.value = false))
watch(
  appealImage,
  () => (appealImageFailed.value = false),
)

// --- visibility + prefers-reduced-motion
let motionMql = null

const onVisibilityChange = () =>
  document.hidden ? stopAutoplay() : startAutoplay()
const onMotionChange = e => (reducedMotion.value = e.matches)

onMounted(() => {
  motionMql = window.matchMedia('(prefers-reduced-motion: reduce)')
  reducedMotion.value = motionMql.matches
  motionMql.addEventListener?.('change', onMotionChange)
  document.addEventListener('visibilitychange', onVisibilityChange)
  bumpAutoplay()
})

onBeforeUnmount(() => {
  stopAutoplay()
  motionMql?.removeEventListener?.('change', onMotionChange)
  document.removeEventListener('visibilitychange', onVisibilityChange)
})
</script>

<template>
  <section class="inf-panel">
    <div class="panel-grid">
      <!-- Запись на приём -->
      <div
        class="appointment-section"
        role="region"
        aria-label="Запись на приём"
      >
        <div class="section-heading">
          <span class="heading-icon" aria-hidden="true"><UIcon name="i-tabler-calendar-check" :size="26" mode="svg" aria-hidden="true" /></span>
          <div>
            <h2>Запись на приём</h2>
          </div>
        </div>

        <div class="appointment-content">
          <div class="appointment-links">
            <a
              v-if="settings.registryUrl"
              class="appointment-link registry-link"
              :href="settings.registryUrl"
              target="_blank"
              rel="noopener noreferrer"
            >
              <span class="link-symbol" aria-hidden="true"><UIcon name="i-tabler-external-link" :size="20" mode="svg" aria-hidden="true" /></span>
              <span>
                <strong>Регистратура28</strong>
                <small>Запись на приём онлайн</small>
              </span>
            </a>

            <a
              v-if="settings.gosuslugiUrl"
              class="appointment-link gosuslugi-link"
              :href="settings.gosuslugiUrl"
              target="_blank"
              rel="noopener noreferrer"
            >
              <span class="link-symbol" aria-hidden="true"><UIcon name="i-tabler-external-link" :size="20" mode="svg" aria-hidden="true" /></span>
              <span>
                <strong>Госуслуги</strong>
                <small>Запись через портал</small>
              </span>
            </a>
          </div>

          <div v-if="settings.phone && telHref" class="call-center">
            <span class="phone-symbol" aria-hidden="true"><UIcon name="i-tabler-phone" :size="24" mode="svg" aria-hidden="true" /></span>
            <div>
              <span class="call-center-label">Кол-центр</span>
              <a class="phone-number" :href="telHref">
                {{ settings.phone }}
              </a>
            </div>
          </div>
        </div>
      </div>

      <!-- Доска почёта -->
      <div
        class="honor-section"
        role="region"
        :aria-label="settings.honorTitle || 'Доска почёта'"
      >
        <div class="section-heading">
          <span class="heading-icon" aria-hidden="true"><UIcon name="i-tabler-award" :size="26" mode="svg" aria-hidden="true" /></span>
          <div>
            <h2>{{ settings.honorTitle || 'Доска почёта' }}</h2>
            <p>
              {{ settings.honorDescription || 'Наши специалисты и их достижения' }}
            </p>
          </div>
        </div>

        <div v-if="categories.length" class="honor-content">
          <div
            class="category-tabs"
            role="tablist"
            aria-label="Категории сотрудников"
          >
            <button
              v-for="(category, index) in categories"
              :id="tabId(index)"
              :key="category.id ?? index"
              type="button"
              role="tab"
              class="category-tab"
              :class="{ active: activeCategory === category }"
              :aria-selected="activeCategory === category"
              :aria-controls="panelId"
              :tabindex="activeCategory === category ? 0 : -1"
              @click="selectCategory(category)"
              @keydown="onTabKeydown($event, index)"
            >
              {{ category.name }}
            </button>
          </div>

          <div
            :id="panelId"
            role="tabpanel"
            :aria-labelledby="tabId(activeCategoryIndex)"
            tabindex="0"
          >
            <div
              v-if="activeEmployee"
              class="employee-card"
              @mouseenter="isHovered = true"
              @mouseleave="isHovered = false"
              @focusin="isHovered = true"
              @focusout="isHovered = false"
            >
              <div :key="activeCategoryIndex + '-' + clampedIndex" class="employee-photo-wrap">
                <img
                  v-if="activeEmployee.photo && !photoFailed"
                  :key="activeEmployee.photo"
                  class="employee-photo"
                  :src="activeEmployee.photo"
                  :alt="activeEmployee.name || 'Фотография сотрудника'"
                  loading="lazy"
                  decoding="async"
                  @error="photoFailed = true"
                />

                <div v-else class="employee-photo-placeholder">
                  <UIcon name="i-tabler-user" :size="48" mode="svg" aria-hidden="true" />
                  <small v-if="!activeEmployee.demo">Фото не добавлено</small>
                </div>
              </div>

              <div class="employee-info">
                <span class="employee-category">
                  {{ activeEmployee.demo ? 'Тестовая карточка' : activeCategory?.name }}
                </span>

                <h3>{{ activeEmployee.name || 'Имя сотрудника не указано' }}</h3>

                <p v-if="activeEmployee.position" class="employee-position">
                  {{ activeEmployee.position }}
                </p>

                <p
                  v-if="activeEmployee.description"
                  class="employee-description"
                >
                  {{ activeEmployee.description }}
                </p>

                <div class="employee-navigation">
                  <div class="employee-count" aria-live="polite">
                    {{ clampedIndex + 1 }} из {{ employees.length }}
                  </div>

                  <div class="employee-arrows">
                    <button
                      type="button"
                      class="pause-toggle"
                      :aria-pressed="isManuallyPaused"
                      :aria-label="
                        isManuallyPaused
                          ? 'Возобновить автопрокрутку'
                          : 'Приостановить автопрокрутку'
                      "
                      :disabled="employees.length < 2"
                      @click="togglePause"
                    >
                      <UIcon :name="isManuallyPaused ? 'i-tabler-player-play' : 'i-tabler-player-pause'" :size="18" mode="svg" aria-hidden="true" />
                    </button>

                    <button
                      type="button"
                      aria-label="Предыдущий сотрудник"
                      :disabled="employees.length < 2"
                      @click="previousEmployee"
                    >
                      <UIcon name="i-tabler-chevron-left" :size="20" mode="svg" aria-hidden="true" />
                    </button>

                    <button
                      type="button"
                      aria-label="Следующий сотрудник"
                      :disabled="employees.length < 2"
                      @click="nextEmployee"
                    >
                      <UIcon name="i-tabler-chevron-right" :size="20" mode="svg" aria-hidden="true" />
                    </button>
                  </div>
                </div>

                <a
                  v-if="settings.allSpecialistsUrl"
                  class="all-specialists-link"
                  :href="settings.allSpecialistsUrl"
                >
                  Все специалисты
                  <span aria-hidden="true"><UIcon name="i-tabler-arrow-right" :size="20" mode="svg" aria-hidden="true" /></span>
                </a>
              </div>
            </div>

            <div v-else :key="activeCategoryIndex" class="empty-employees">
              <UIcon name="i-tabler-users" :size="28" mode="svg" aria-hidden="true" />
              <p>В этой категории пока нет сотрудников.</p>
              <small>Добавьте сотрудников через конструктор страницы.</small>
            </div>
          </div>
        </div>

        <div v-else class="empty-employees">
          <UIcon name="i-tabler-users" :size="28" mode="svg" aria-hidden="true" />
          <p>Категории сотрудников пока не добавлены.</p>
        </div>
      </div>

      <!-- Электронные обращения -->
      <div
        v-if="settings.appealUrl || settings.appealImage"
        class="appeal-banner"
        :class="{ 'appeal-banner-text-only': appealImageFailed }"
      >
        <div class="appeal-copy">
          <h2>Недовольны работой поликлиники?</h2>
          <a
            v-if="settings.appealUrl"
            class="appeal-action"
            :href="settings.appealUrl"
            :target="isExternalAppeal ? '_blank' : undefined"
            :rel="isExternalAppeal ? 'noopener noreferrer' : undefined"
          >
            Написать о проблеме
          </a>
        </div>

        <div v-if="!appealImageFailed" class="appeal-media">
          <img
            :key="appealImage"
            class="appeal-image"
            :src="appealImage"
            alt="Госуслуги. Решаем вместе"
            loading="lazy"
            decoding="async"
            @error="appealImageFailed = true"
          />
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.inf-panel {
  container: inf-panel / inline-size;
  --panel-padding: 26px;
  --panel-graphite: var(--brand-graphite, #313b48);
  --panel-on-orange: var(--brand-graphite-dark, #252d37);
  --panel-gray: var(--brand-gray, #dbe0e8);
  --panel-accent: var(--brand-orange, #ff6f15);
  --panel-surface: var(--brand-white, #fff);
  --panel-raised: var(--brand-gray-light, #f4f5f7);
  --panel-border: var(--panel-gray);
  --panel-text: var(--panel-graphite);
  --panel-muted: #505d6b;
  --panel-highlight: var(--panel-graphite);
}

.panel-grid {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
  gap: 24px;
  width: 100%;
  color: var(--panel-text);
  align-items: stretch;
}

.appointment-section,
.honor-section {
  min-width: 0;
  padding: var(--panel-padding);
  background: var(--panel-surface);
  border: 1px solid var(--panel-border);
  border-radius: 14px;
  box-shadow: 0 4px 16px rgb(49 59 72 / 5%);
}

.appointment-section {
  --panel-surface: var(--panel-graphite);
  --panel-text: #fff;
  --panel-muted: var(--panel-gray);
  --panel-highlight: var(--panel-accent);
  color: var(--panel-text);
  --panel-raised: color-mix(in srgb, var(--panel-graphite), black 16%);
  --panel-border: color-mix(in srgb, var(--panel-graphite), var(--panel-gray) 34%);
}

.section-heading {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 22px;
}

.heading-icon {
  display: flex;
  flex: 0 0 48px;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  color: var(--panel-on-orange);
  background: var(--panel-accent);
  border-radius: 12px;
  font-size: 28px;
  font-weight: 700;
}

.section-heading h2 {
  margin: 0;
  color: var(--panel-text);
  font-size: 23px;
  line-height: 1.3;
}

.section-heading p {
  margin: 6px 0 0;
  color: var(--panel-muted);
  font-size: 14px;
  line-height: 1.5;
}

.appointment-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.appointment-links {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 12px;
}

.appointment-link,
.call-center {
  padding: 12px;
  background: var(--panel-raised);
  border: 1px solid var(--panel-border);
  border-radius: 12px;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.appointment-link {
  color: inherit;
  text-decoration: none;
}

.appointment-link:is(:hover, :focus-visible) {
  border-color: var(--panel-accent);
  text-decoration: underline;
}

.link-symbol,
.phone-symbol {
  color: var(--panel-accent);
  display: flex;
  flex: 0 0 36px;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
}

.appointment-link strong,
.appointment-link small {
  display: block;
}

.appointment-link strong {
  font-size: 16px;
}

.appointment-link small {
  margin-top: 5px;
  color: var(--panel-muted);
  font-size: 16px;
}

.call-center-label {
  display: block;
  margin-bottom: 6px;
  color: var(--panel-muted);
  font-size: 16px;
}

.phone-number {
  color: inherit;
  font-size: 17px;
  font-weight: 700;
  text-decoration: none;
  white-space: nowrap;
}

.phone-number:hover {
  text-decoration: underline;
}

.appeal-banner {
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  overflow: hidden;
  border: 1px solid var(--panel-graphite);
  border-radius: 14px;
}

.appeal-banner-text-only {
  grid-template-columns: minmax(0, 1fr);
}

.appeal-copy {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  gap: 20px;
  padding: clamp(20px, 4cqi, 56px);
  background: var(--panel-surface);
  color: var(--panel-on-orange);
}

.appeal-copy h2 {
  margin: 0;
  font-size: clamp(23px, 3cqi, 40px);
  font-weight: 700;
  line-height: 1.2;
  overflow-wrap: anywhere;
}

.appeal-media {
  display: grid;
  align-items: end;
  min-width: 0;
  background: #f6eeeb;
}

.appeal-image {
  display: block;
  width: 100%;
  height: auto;
}

.appeal-action {
  display: inline-flex;
  align-items: center;
  min-height: 44px;
  padding: 10px 18px;
  border-radius: 8px;
  background: var(--panel-accent);
  color: var(--panel-surface);
  font-size: 15px;
  font-weight: 700;
  text-decoration: none;
}

.appeal-action:is(:hover, :focus-visible) {
  background: var(--panel-on-orange);
  text-decoration: underline;
}

.appeal-action:focus-visible {
  outline: 2px solid var(--panel-on-orange);
  outline-offset: 3px;
}

.honor-content {
  display: grid;
  gap: 20px;
}

.category-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--panel-border);
}

.category-tab {
  padding: 10px 14px;
  color: var(--panel-text);
  background: var(--panel-raised);
  border: 1px solid var(--panel-border);
  border-radius: 8px;
  font: inherit;
  font-size: 13px;
  text-align: left;
  cursor: pointer;
}

.category-tab:hover {
  border-color: var(--panel-accent);
}

.category-tab:focus-visible {
  outline: 2px solid var(--panel-accent);
  outline-offset: 2px;
}

.category-tab.active {
  color: var(--panel-on-orange);
  background: var(--panel-accent);
  border-color: var(--panel-text);
}

.employee-card {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 2fr);
  gap: 18px;
  padding: 14px;
  background: var(--panel-raised);
  border: 1px solid var(--panel-border);
  border-radius: 12px;
  align-items: stretch;
}

.employee-photo-wrap {
  overflow: hidden;
  background: var(--panel-surface);
  border-radius: 12px;
}

.employee-photo {
  display: block;
  width: 100%;
  height: 100%;
  min-height: 164px;
  max-height: 360px;
  object-fit: cover;
  object-position: center top;
}

.employee-photo-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: 280px;
  color: var(--panel-muted);
}

.employee-photo-placeholder span {
  font-size: 56px;
}

.employee-photo-placeholder small {
  font-size: 12px;
}

.employee-info {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  min-width: 0;
  padding: 8px 0;
}

.employee-category {
  color: var(--panel-highlight);
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.employee-info h3 {
  margin: 12px 0 0;
  color: var(--panel-text);
  font-size: 24px;
  line-height: 1.35;
  overflow-wrap: anywhere;
}

.employee-position {
  margin: 10px 0 0;
  color: var(--panel-text);
  font-size: 15px;
  line-height: 1.6;
}

.employee-description {
  margin: 12px 0 0;
  color: var(--panel-muted);
  font-size: 14px;
  line-height: 1.7;
}

.employee-navigation {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  width: 100%;
  margin-top: auto;
  padding-top: 24px;
}

.employee-count {
  color: var(--panel-muted);
  font-size: 13px;
}

.employee-arrows {
  display: flex;
  gap: 8px;
}

.employee-arrows button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  color: var(--panel-text);
  background: var(--panel-raised);
  border: 1px solid var(--panel-border);
  border-radius: 9px;
  font-size: 27px;
  line-height: 1;
  cursor: pointer;
}

.employee-arrows button:focus-visible {
  outline: 2px solid var(--panel-accent);
  outline-offset: 2px;
}

.employee-arrows button:hover:not(:disabled) {
  color: var(--panel-on-orange);
  background: var(--panel-accent);
}

.employee-arrows button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

/* Кнопка паузы/плей — компактнее стрелок */
.employee-arrows .pause-toggle {
  font-size: 13px;
  letter-spacing: 1px;
}

.all-specialists-link {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-top: 18px;
  color: var(--panel-text);
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
}

.all-specialists-link:hover {
  color: var(--panel-highlight);
  text-decoration: underline;
}

.empty-employees {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 180px;
  padding: 24px;
  color: var(--panel-muted);
  background: var(--panel-raised);
  border: 1px dashed var(--panel-border);
  border-radius: 12px;
  text-align: center;
}

.empty-employees > span {
  font-size: 32px;
}

.empty-employees p {
  margin: 0;
  font-size: 15px;
}

.empty-employees small {
  font-size: 12px;
}

/* --- Адаптив --- */
@container inf-panel (max-width: 820px) {
  /* Сетка схлопывается в одну колонку */
  .panel-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .appointment-content {
    flex-direction: column;
  }

  .call-center {
    min-width: 0;
  }

}

@container inf-panel (max-width: 520px) {
  .panel-grid {
    --panel-padding: 18px;
    gap: 16px;
  }

  .employee-card {
    grid-template-columns: minmax(0, 1fr);
  }

  .section-heading h2 {
    font-size: 20px;
  }

  /* Дополнительные правила «UI 2.0.1: mobile viewport» */
  .appointment-content {
    flex-direction: column;
    min-width: 0;
  }

  .appointment-content > * {
    width: 100%;
    max-width: 100%;
    min-width: 0;
  }

  .appointment-links {
    grid-template-columns: minmax(0, 1fr);
  }

  .call-center {
    min-width: 0;
    max-width: 100%;
  }

  .call-center * {
    overflow-wrap: anywhere;
  }

  .appeal-banner {
    grid-template-columns: minmax(0, 1fr);
  }

  .employee-info h3 {
    font-size: 21px;
  }

  .category-tabs {
    flex-direction: column;
  }

  .category-tab {
    width: 100%;
  }
}
@media (prefers-reduced-motion: no-preference) {
  .appointment-link,
  .call-center {
    animation: appointment-slide 300ms ease-out both;
  }

  .appointment-link + .appointment-link {
    animation-delay: 50ms;
  }

  .call-center {
    animation-delay: 100ms;
  }

  .honor-section .heading-icon {
    animation: honor-icon-in 370ms ease-out both;
  }

  .employee-photo-wrap,
  .empty-employees {
    animation: honor-content-in 240ms ease-out both;
  }

  .appeal-media {
    animation: appeal-reveal 420ms ease-out both;
  }

  .appointment-link,
  .category-tab,
  .employee-arrows button,
  .appeal-action {
    transition: background-color 180ms, border-color 180ms, color 180ms;
  }
}

@keyframes appointment-slide {
  from {
    opacity: 0;
    transform: translateX(-8px);
  }
}

@keyframes honor-icon-in {
  from {
    opacity: 0.5;
    transform: rotate(-12deg) scale(0.88);
  }
}

@keyframes honor-content-in {
  from {
    opacity: 0.55;
    transform: translateY(4px);
  }
}

@keyframes appeal-reveal {
  from {
    opacity: 0.45;
    clip-path: inset(0 0 14% 0);
  }

  to {
    clip-path: inset(0);
  }
}
</style>
