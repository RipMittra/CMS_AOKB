<script setup>
import { ref, computed, nextTick, onMounted, onBeforeUnmount, watch } from 'vue'

const props = defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})

const awards = computed(() =>
  Array.isArray(props.settings?.awards)
    ? props.settings.awards.filter(award => award.image)
    : [],
)

const track = ref(null)
const activeIndex = ref(0)
const transitionEnabled = ref(true)
const selectedAward = ref(null)
let previousBodyOverflow = ''

const loopAwards = computed(() => awards.value.length < 2
  ? awards.value
  : [...awards.value, ...awards.value, ...awards.value])

function updatePosition() {
  if (!track.value || !awards.value.length) return

  const cards = track.value.children
  const card = cards[activeIndex.value]

  if (!card) return

  transitionEnabled.value = true
  track.value.style.transform = `translateX(-${card.offsetLeft}px)`
}

function move(direction) {
  if (awards.value.length < 2) return

  activeIndex.value += direction
  updatePosition()
}

function handleTransitionEnd() {
  const count = awards.value.length

  if (!count) return

  if (activeIndex.value < count) {
    activeIndex.value += count
    resetPosition()
  } else if (activeIndex.value >= count * 2) {
    activeIndex.value -= count
    resetPosition()
  }
}

async function resetPosition() {
  // The immediate watcher also runs during SSR; animation is browser-only.
  if (typeof window === 'undefined') return
  transitionEnabled.value = false
  await nextTick()

  if (track.value) {
    const card = track.value.children[activeIndex.value]

    if (card) {
      track.value.style.transform = `translateX(-${card.offsetLeft}px)`
    }
  }

  requestAnimationFrame(() => {
    transitionEnabled.value = true
  })
}

function openAward(award) {
  selectedAward.value = award
  previousBodyOverflow = document.body.style.overflow
  document.body.style.overflow = 'hidden'
}

function closeAward() {
  selectedAward.value = null
  document.body.style.overflow = previousBodyOverflow
}

function onKeydown(event) {
  if (event.key === 'Escape') closeAward()
  if (!selectedAward.value) return

  if (event.key === 'ArrowRight') move(1)
  if (event.key === 'ArrowLeft') move(-1)
}

watch(
  awards,
  async () => {
    activeIndex.value = awards.value.length > 1 ? awards.value.length : 0
    await nextTick()
    resetPosition()
  },
  { immediate: true },
)

onMounted(() => {
  window.addEventListener('resize', updatePosition)
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', updatePosition)
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = previousBodyOverflow
})
</script>

<template>
  <section class="awards-section">
    <div class="awards-heading">
      <div class="awards-heading-mark" aria-hidden="true"></div>
      <div>
        <h2>{{ settings.title || 'Наши награды' }}</h2>
        <p v-if="settings.description">{{ settings.description }}</p>
      </div>
    </div>

    <div v-if="awards.length" class="awards-carousel">
      <button
        v-if="awards.length > 1"
        class="carousel-arrow arrow-left"
        type="button"
        aria-label="Предыдущие награды"
        @click="move(-1)"
      >
        ‹
      </button>

      <div class="awards-viewport">
        <div
          ref="track"
          class="awards-track"
          :class="{ 'no-transition': !transitionEnabled }"
          @transitionend="handleTransitionEnd"
        >
          <button
            v-for="(award, index) in loopAwards"
            :key="`${award.id}-${index}`"
            type="button"
            class="award-card"
            :aria-label="`Увеличить изображение: ${award.title || 'Награда'}`"
            @click="openAward(award)"
          >
            <div class="award-image-wrap">
              <img
                :src="award.image"
                :alt="award.title || 'Награда медицинской организации'"
                class="award-image"
                loading="lazy"
              />
              <span class="zoom-indicator" aria-hidden="true">↗</span>
            </div>

            <span v-if="award.title" class="award-title">
              {{ award.title }}
            </span>
          </button>
        </div>
      </div>

      <button
        v-if="awards.length > 1"
        class="carousel-arrow arrow-right"
        type="button"
        aria-label="Следующие награды"
        @click="move(1)"
      >
        ›
      </button>
    </div>

    <div v-else class="awards-empty">
      Фотографии наград пока не добавлены.
    </div>

    <div
      v-if="selectedAward"
      class="award-lightbox"
      role="dialog"
      aria-modal="true"
      :aria-label="selectedAward.title || 'Просмотр награды'"
      @click.self="closeAward"
    >
      <button
        class="lightbox-close"
        type="button"
        aria-label="Закрыть просмотр"
        @click="closeAward"
      >
        ×
      </button>

      <figure class="lightbox-content">
        <img
          :src="selectedAward.image"
          :alt="selectedAward.title || 'Награда'"
          class="lightbox-image"
        />
        <figcaption v-if="selectedAward.title">
          {{ selectedAward.title }}
        </figcaption>
      </figure>
    </div>
  </section>
</template>

<style scoped>
.awards-section {
  width: 100%;
  padding: 28px 0;
  color: #26384b;
}

.awards-heading {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 24px;
}

.awards-heading-mark {
  width: 5px;
  height: 42px;
  flex: 0 0 5px;
  background: #267bb9;
  border-radius: 4px;
}

.awards-heading h2 {
  margin: 0;
  color: #174c82;
  font-size: 26px;
  line-height: 1.3;
}

.awards-heading p {
  margin: 6px 0 0;
  color: #6d7d8e;
  font-size: 14px;
}

.awards-carousel {
  position: relative;
  padding: 0 4px;
}

.awards-viewport {
  overflow: hidden;
  width: 100%;
}

.awards-track {
  display: flex;
  align-items: stretch;
  gap: 20px;
  width: max-content;
  transform: translateX(0);
  transition: transform 0.45s ease;
  will-change: transform;
}

.awards-track.no-transition {
  transition: none;
}

.award-card {
  display: flex;
  flex: 0 0 220px;
  flex-direction: column;
  gap: 12px;
  width: 220px;
  padding: 0;
  border: 0;
  background: transparent;
  color: inherit;
  text-align: left;
  cursor: zoom-in;
}

.award-image-wrap {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 270px;
  padding: 10px;
  overflow: hidden;
  background: #fff;
  border: 1px solid #e0e7ee;
  border-radius: 12px;
  box-shadow: 0 4px 14px rgb(30 60 90 / 6%);
}

.award-image {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
  transition: transform 0.3s ease;
}

.award-card:hover .award-image {
  transform: scale(1.035);
}

.zoom-indicator {
  position: absolute;
  right: 10px;
  bottom: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  color: #174c82;
  background: rgb(255 255 255 / 94%);
  border-radius: 50%;
  opacity: 0;
  transition: opacity 0.2s;
}

.award-card:hover .zoom-indicator,
.award-card:focus-visible .zoom-indicator {
  opacity: 1;
}

.award-title {
  color: #315570;
  font-size: 14px;
  font-weight: 600;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.carousel-arrow {
  position: absolute;
  z-index: 2;
  top: 42%;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  padding: 0 0 4px;
  color: #fff;
  background: #1766a5;
  border: 0;
  border-radius: 50%;
  box-shadow: 0 3px 12px rgb(0 0 0 / 16%);
  font-size: 34px;
  line-height: 1;
  cursor: pointer;
  opacity: 0;
  pointer-events: none;
  transform: translateY(-50%);
  transition: opacity 0.2s, background 0.2s;
}

.awards-carousel:hover .carousel-arrow,
.awards-carousel:focus-within .carousel-arrow {
  opacity: 1;
  pointer-events: auto;
}

.carousel-arrow:hover {
  background: #e87524;
}

.arrow-left {
  left: -12px;
}

.arrow-right {
  right: -12px;
}

.awards-empty {
  padding: 30px 20px;
  color: #718194;
  background: #f8fafc;
  border: 1px dashed #d5e0e9;
  border-radius: 12px;
  text-align: center;
}

.award-lightbox {
  position: fixed;
  z-index: 9999;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 50px 24px 24px;
  background: rgb(10 20 32 / 88%);
  cursor: zoom-out;
}

.lightbox-close {
  position: absolute;
  top: 16px;
  right: 22px;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 46px;
  height: 46px;
  color: #fff;
  background: rgb(255 255 255 / 14%);
  border: 1px solid rgb(255 255 255 / 35%);
  border-radius: 50%;
  font-size: 34px;
  line-height: 1;
  cursor: pointer;
}

.lightbox-close:hover {
  background: rgb(255 255 255 / 25%);
}

.lightbox-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  max-width: 100%;
  max-height: 100%;
  margin: 0;
  cursor: default;
}

.lightbox-image {
  display: block;
  max-width: min(100%, 1100px);
  max-height: calc(100vh - 120px);
  object-fit: contain;
  border-radius: 4px;
}

.lightbox-content figcaption {
  color: #fff;
  font-size: 15px;
  text-align: center;
}

@media (max-width: 600px) {
  .awards-heading h2 {
    font-size: 22px;
  }

  .award-card {
    flex-basis: 185px;
    width: 185px;
  }

  .award-image-wrap {
    height: 230px;
  }

  .carousel-arrow {
    width: 36px;
    height: 36px;
    font-size: 29px;
  }

  .arrow-left {
    left: 0;
  }

  .arrow-right {
    right: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .awards-track,
  .award-image,
  .carousel-arrow {
    transition: none;
  }
}
@media (max-width: 600px) {
  .awards-section, .awards-carousel, .awards-viewport { max-width: 100%; min-width: 0; }
  .award-card { flex-basis: min(185px, calc(100vw - 65px)); width: min(185px, calc(100vw - 65px)); }
}
</style>