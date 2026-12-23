<script setup>
import { computed, ref, watch, onMounted, onUnmounted } from 'vue'
import RichTextContent from '~/components/ui/RichTextContent.vue'

const props = defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})

const currentIndex = ref(0)
let autoplayTimer = null

// Поддержка нового формата slides и старого title/description.
const slides = computed(() => {
  const settings = props.settings ?? {}

  if (Array.isArray(settings.slides)) {
    return settings.slides
  }

  return [
    {
      id: 'legacy-hero-slide',
      title: settings.title ?? '',
      description: settings.description ?? '',
      mediaUrl: settings.mediaUrl ?? '',
      mediaType: settings.mediaType ?? 'image',
      showButton: settings.showButton ?? true,
      buttonText: settings.buttonText ?? 'Подробнее',
      buttonUrl: settings.buttonUrl ?? '',
    },
  ]
})

const currentSlide = computed(
  () => slides.value[currentIndex.value] ?? null,
)

const isVideo = computed(() => {
  const slide = currentSlide.value

  if (!slide) return false
  if (slide.mediaType === 'video') return true
  if (slide.mediaType === 'image') return false

  return /\.(mp4|webm|ogg|avi|mov|m4v)(?:[?#].*)?$/i.test(
    slide.mediaUrl ?? '',
  )
})

const intervalSeconds = computed(() => {
  const value = Number(props.settings?.intervalSeconds)
  return Number.isFinite(value) && value > 0 ? value : 5
})

function goTo(index, resetTimer = true) {
  const count = slides.value.length
  if (!count) return

  currentIndex.value = (index + count) % count
  if (resetTimer) startAutoplay()
}

function previousSlide() {
  goTo(currentIndex.value - 1)
}

function nextSlide() {
  goTo(currentIndex.value + 1)
}

function stopAutoplay() {
  if (autoplayTimer !== null) {
    clearInterval(autoplayTimer)
    autoplayTimer = null
  }
}

function startAutoplay() {
  stopAutoplay()

  if (
    props.settings?.autoplay === false ||
    slides.value.length < 2
  ) {
    return
  }

  autoplayTimer = setInterval(() => {
    goTo(currentIndex.value + 1, false)
  }, intervalSeconds.value * 1000)
}

watch(
  () => [
    slides.value.length,
    props.settings?.autoplay,
    intervalSeconds.value,
  ],
  () => {
    if (currentIndex.value >= slides.value.length) {
      currentIndex.value = Math.max(0, slides.value.length - 1)
    }

    startAutoplay()
  },
)

watch(
  () => slides.value.map((slide) => slide.id),
  (ids) => {
    if (!ids.length) {
      currentIndex.value = 0
      return
    }

    if (currentIndex.value >= ids.length) {
      currentIndex.value = 0
    }
  },
)

onMounted(startAutoplay)
onUnmounted(stopAutoplay)
</script>

<template>
  <section class="hero-banner" aria-label="Главный баннер">
    <div
      v-if="currentSlide"
      class="hero-slide"
      :key="currentSlide.id ?? currentIndex"
    >
      <video
        v-if="isVideo && currentSlide.mediaUrl"
        class="hero-media"
        :src="currentSlide.mediaUrl"
        autoplay
        muted
        loop
        playsinline
        aria-hidden="true"
      />

      <img
        v-else-if="currentSlide.mediaUrl"
        class="hero-media"
        :src="currentSlide.mediaUrl"
        :alt="currentSlide.title || 'Главный баннер'"
      />

      <div class="hero-placeholder" v-else aria-hidden="true"></div>

      <div class="hero-overlay"></div>

      <div class="hero-content">
        <h1 v-if="currentSlide.title">
          {{ currentSlide.title }}
        </h1>

        <RichTextContent v-if="typeof currentSlide.descriptionHtml === 'string'"
          class="hero-description" :html="currentSlide.descriptionHtml" />
        <p v-else-if="currentSlide.description">
          {{ currentSlide.description }}
        </p>

        <a
          v-if="currentSlide.showButton && currentSlide.buttonText"
          class="hero-button"
          :href="currentSlide.buttonUrl || '#services'"
        >
          {{ currentSlide.buttonText }}
        </a>
      </div>

      <template v-if="slides.length > 1">
        <button
          type="button"
          class="hero-arrow hero-arrow-left"
          aria-label="Предыдущий слайд"
          @click="previousSlide"
        >
          <UIcon name="i-tabler-chevron-left" mode="svg" :size="20" aria-hidden="true" />
        </button>

        <button
          type="button"
          class="hero-arrow hero-arrow-right"
          aria-label="Следующий слайд"
          @click="nextSlide"
        >
          <UIcon name="i-tabler-chevron-right" mode="svg" :size="20" aria-hidden="true" />
        </button>
      </template>
    </div>

    <div
      v-if="slides.length > 1"
      class="hero-dots"
      aria-label="Выбор слайда"
    >
      <button
        v-for="(slide, index) in slides"
        :key="slide.id ?? index"
        type="button"
        class="hero-dot"
        :class="{ active: currentIndex === index }"
        :aria-label="`Перейти к слайду ${index + 1}`"
        :aria-current="currentIndex === index ? 'true' : undefined"
        @click="goTo(index)"
      />
    </div>
  </section>
</template>

<style scoped>
.hero-banner {
  width: 100%;
  min-width: 0;
}

.hero-slide {
  position: relative;
  isolation: isolate;
  min-height: 460px;
  overflow: hidden;
  border-radius: 16px;
  background: #eaf2f7;
  color: #fff;
}

.hero-media,
.hero-placeholder,
.hero-overlay {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.hero-media {
  z-index: -2;
  display: block;
  object-fit: cover;
}

.hero-placeholder {
  z-index: -2;
  display: grid;
  place-items: center;
  padding: 24px;
  color: #36536a;
  text-align: center;
}

.hero-overlay {
  z-index: -1;
}

.hero-content {
  display: flex;
  min-height: 460px;
  max-width: 780px;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  padding: 56px 76px;
}

.hero-content h1 {
  max-width: 760px;
  margin: 0 0 20px;
  color: #fff;
  font-size: clamp(28px, 4vw, 48px);
  font-weight: 700;
  line-height: 1.15;
  overflow-wrap: anywhere;
}

.hero-content p, .hero-description :deep(p) {
  max-width: 650px;
  margin: 0 0 28px;
  color: rgb(255 255 255 / 94%);
  font-size: clamp(15px, 1.5vw, 19px);
  line-height: 1.65;
  overflow-wrap: anywhere;
}

.hero-button {
  display: inline-flex;
  min-height: 46px;
  align-items: center;
  justify-content: center;
  padding: 12px 24px;
  border: 0;
  border-radius: 8px;
  background: #f36b0a;
  color: #fff;
  font-size: 15px;
  font-weight: 700;
  text-decoration: none;
  transition: background 0.2s ease;
}

.hero-button:hover {
  background: #d95700;
}

.hero-arrow {
  position: absolute;
  top: 50%;
  z-index: 2;
  display: grid;
  width: 44px;
  height: 54px;
  place-items: center;
  transform: translateY(-50%);
  border: 1px solid rgb(255 255 255 / 50%);
  border-radius: 8px;
  background: rgb(0 0 0 / 28%);
  color: #fff;
  font-size: 38px;
  line-height: 1;
  cursor: pointer;
}

.hero-arrow:hover {
  background: rgb(0 0 0 / 55%);
}

.hero-arrow-left {
  left: 16px;
}

.hero-arrow-right {
  right: 16px;
}

.hero-dots {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 10px;
  padding: 18px 12px 0;
}

.hero-dot {
  width: 10px;
  height: 10px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: #c4d0d9;
  cursor: pointer;
  transition:
    width 0.2s ease,
    background 0.2s ease;
}

.hero-dot.active {
  width: 26px;
  border-radius: 8px;
  background: #ff6f15;
}

@media (max-width: 700px) {
  .hero-slide,
  .hero-content {
    min-height: 380px;
  }

  .hero-content {
    padding: 48px 54px;
  }

  .hero-arrow {
    width: 34px;
    height: 44px;
    font-size: 30px;
  }

  .hero-arrow-left {
    left: 8px;
  }

  .hero-arrow-right {
    right: 8px;
  }
}

@media (max-width: 480px) {
  .hero-slide {
    border-radius: 10px;
  }

  .hero-slide,
  .hero-content {
    min-height: 340px;
  }

  .hero-content {
    padding: 36px 40px;
  }
}

/* UI 2.0.1: mobile viewport and overflow fixes */
@media (max-width: 480px) {
  .hero-banner, .hero-slide { max-width: 100%; min-width: 0; }
  .hero-slide, .hero-content { min-height: 320px; }
  .hero-content { width: 100%; max-width: 100%; box-sizing: border-box; padding: 52px 44px 58px; }
  .hero-content h1, .hero-content h2 { font-size: clamp(22px, 6vw, 30px); line-height: 1.2; overflow-wrap: anywhere; }
  .hero-content p, .hero-description :deep(p) { font-size: 14px; overflow-wrap: anywhere; }
  .hero-arrow { width: 30px; height: 38px; }
}
</style>
<style scoped>
.hero-slide {background:linear-gradient(115deg,#26313e,#3f4c5c);}
.hero-slide .hero-placeholder {background:radial-gradient(ellipse at 85% 20%,#ff6f1540,transparent 55%),linear-gradient(120deg,#26313e,#465669);}
/* .hero-slide .hero-overlay {background:linear-gradient(90deg,#19232dcc,#19232d33);z-index:-1;} */
.hero-slide .hero-content h1,.hero-slide .hero-content p,.hero-description {color:var(--block-text-color,#fff);}
.hero-description :deep(a) {color:inherit;}
.hero-slide .hero-content h1 {font-size:clamp(28px,4vw,52px);line-height:1.15;letter-spacing:-.035em;}
.hero-slide .hero-button {background:#ff6f15;color:#202a35;border-radius:8px;}
</style>
