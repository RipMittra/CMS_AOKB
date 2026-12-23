<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  slides: {
    type: Array,
    default: () => [],
  },
})

const currentIndex = ref(0)

const safeSlides = computed(() =>
  props.slides.length
    ? props.slides
    : [{
        id: 'default-slide',
        image: '',
      }],
)

const currentSlide = computed(
  () => safeSlides.value[currentIndex.value],
)

function previousSlide() {
  currentIndex.value =
    (currentIndex.value - 1 + safeSlides.value.length)
    % safeSlides.value.length
}

function nextSlide() {
  currentIndex.value =
    (currentIndex.value + 1) % safeSlides.value.length
}

watch(
  () => props.slides.length,
  (length) => {
    if (currentIndex.value >= length) {
      currentIndex.value = 0
    }
  },
)
</script>

<template>
  <section class="content-slider">
    <div
      class="slider-slide"
      :style="currentSlide.image
        ? { backgroundImage: `url('${currentSlide.image}')` }
        : {}"
    >
      <button
        class="slider-arrow slider-arrow-left"
        type="button"
        aria-label="Предыдущий слайд"
        @click="previousSlide"
      >
        <UIcon name="i-tabler-chevron-left" mode="svg" :size="20" aria-hidden="true" />
      </button>

      <button
        class="slider-arrow slider-arrow-right"
        type="button"
        aria-label="Следующий слайд"
        @click="nextSlide"
      >
        <UIcon name="i-tabler-chevron-right" mode="svg" :size="20" aria-hidden="true" />
      </button>

      <div
        v-if="safeSlides.length > 1"
        class="slider-indicators"
      >
        <button
          v-for="(slide, index) in safeSlides"
          :key="slide.id ?? index"
          type="button"
          class="slider-indicator"
          :class="{ active: index === currentIndex }"
          :aria-label="`Перейти к слайду ${index + 1}`"
          :aria-current="index === currentIndex ? 'true' : undefined"
          @click="currentIndex = index"
        />
      </div>
    </div>
  </section>
</template>

<style scoped>
.content-slider {
  width: 100%;
  position: relative;
  display: grid;
  overflow: hidden;
  border-radius: 12px;
}

.slider-slide {
  position: relative;
  display: flex;
  align-items: center;
  min-height: 533px;
  padding: 48px 76px;
  color: #fff;
  background-color: #313b48;
  background-position: center;
  background-size: cover;
  transition: background-image 0.25s ease;
}

.slider-content {
  position: relative;
  z-index: 1;
  max-width: 680px;
}

.slider-content h2 {
  margin: 0 0 16px;
  font-size: clamp(26px, 4vw, 42px);
  line-height: 1.2;
}

.slider-content p {
  margin: 0;
  font-size: 18px;
  line-height: 1.6;
}

.slider-arrow {
  position: absolute;
  z-index: 2;
  top: 50%;
  display: grid;
  width: 44px;
  height: 44px;
  place-items: center;
  padding: 0;
  border: 0;
  border-radius: 50%;
  color: #173b55;
  background: #fff;
  font-size: 32px;
  line-height: 1;
  cursor: pointer;
  transform: translateY(-50%);
  box-shadow: 0 2px 10px rgb(0 0 0 / 18%);
}

.slider-arrow:hover {
  background: #e8f3f8;
}

.slider-arrow-left {
  left: 16px;
}

.slider-arrow-right {
  right: 16px;
}

.slider-indicators {
  position: absolute;
  z-index: 2;
  right: 0;
  bottom: 20px;
  left: 0;
  display: flex;
  justify-content: center;
  gap: 10px;
}

.slider-indicator {
  width: 10px;
  height: 10px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: rgb(255 255 255 / 60%);
  cursor: pointer;
}

.slider-indicator.active {
  background: #fff;
  outline: 2px solid rgb(255 255 255 / 70%);
  outline-offset: 3px;
}

@media (max-width: 1296px) {
  .slider-slide {
    min-height: 533px;
    padding: 40px 56px;
  }

  .slider-content p {
    font-size: 16px;
  }

  .slider-arrow {
    width: 36px;
    height: 36px;
    font-size: 26px;
  }

  .slider-arrow-left {
    left: 8px;
  }

  .slider-arrow-right {
    right: 8px;
  }
}

/* UI 2.0.1: mobile viewport and overflow fixes */
@media (max-width: 600px) {
  .content-slider { max-width: 100%; }
  .slider-slide { min-height: 300px; padding: 24px 42px; background-size: contain; background-repeat: no-repeat; background-position: center; }
  .slider-arrow { width: 32px; height: 36px; font-size: 25px; }
}

</style>
