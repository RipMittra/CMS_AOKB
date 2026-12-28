<script setup>
import { computed, ref, watch, onMounted, onBeforeUnmount } from 'vue'

const props = defineProps({
  title: {
    type: String,
    default: 'Наши партнёры',
  },
  description: {
    type: String,
    default: '',
  },
  items: {
    type: Array,
    default: () => [],
  },
  itemsPerView: {
    type: Number,
    default: 4,
  },
})

const currentIndex = ref(0)
const viewportWidth = ref(1200)
function updateViewportWidth() { viewportWidth.value = window.innerWidth }
onMounted(() => { updateViewportWidth(); window.addEventListener('resize', updateViewportWidth) })
onBeforeUnmount(() => window.removeEventListener('resize', updateViewportWidth))

const visibleCount = computed(() => {
  const width = viewportWidth.value

  if (width < 560) return 1
  if (width < 800) return 2
  if (width < 1100) return Math.min(3, props.itemsPerView)

  return Math.max(1, props.itemsPerView)
})

const maxIndex = computed(() =>
  Math.max(0, props.items.length - visibleCount.value),
)

watch(maxIndex, value => { currentIndex.value = Math.min(currentIndex.value, value) })

function prev() {
  currentIndex.value = Math.max(0, currentIndex.value - 1)
}

function next() {
  currentIndex.value = Math.min(
    maxIndex.value,
    currentIndex.value + 1,
  )
}
</script>

<template>
  <section class="organizations">
    <div class="organizations__header">
      <div>
        <h2>{{ title }}</h2>
        <p v-if="description">{{ description }}</p>
      </div>

      <div class="organizations__controls">
        <button
          type="button"
          aria-label="Предыдущие организации"
          :disabled="currentIndex === 0"
          @click="prev"
        >
          <UIcon name="i-tabler-chevron-left" mode="svg" :size="20" aria-hidden="true" />
        </button>

        <button
          type="button"
          aria-label="Следующие организации"
          :disabled="currentIndex >= maxIndex"
          @click="next"
        >
          <UIcon name="i-tabler-chevron-right" mode="svg" :size="20" aria-hidden="true" />
        </button>
      </div>
    </div>

    <div class="organizations__viewport">
      <div
        class="organizations__track"
        :style="{
          transform: `translateX(calc(-${currentIndex} * (100% / ${visibleCount})))`,
        }"
      >
        <div
          v-for="(item, index) in items"
          :key="item.id ?? index"
          class="organizations__item"
          :style="{ flexBasis: `${100 / visibleCount}%` }"
        >
          <a
            v-if="item.url"
            class="organizations__card"
            :href="item.url"
            target="_blank"
            rel="noopener noreferrer"
          >
            <img
              v-if="item.logo"
              :src="item.logo"
              :alt="item.name?.trim() || item.url || 'Логотип организации'"
              loading="lazy"
            />
            <span v-else class="organizations__placeholder">
              {{ item.name?.charAt(0) || 'О' }}
            </span>

            <span v-if="item.name?.trim()" class="organizations__name">
              {{ item.name }}
            </span>
          </a>

          <div v-else class="organizations__card">
            <img
              v-if="item.logo"
              :src="item.logo"
              :alt="item.name?.trim() || item.url || 'Логотип организации'"
              loading="lazy"
            />
            <span v-else class="organizations__placeholder">
              {{ item.name?.charAt(0) || 'О' }}
            </span>

            <span v-if="item.name?.trim()" class="organizations__name">
              {{ item.name }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.organizations {
  padding: 36px 0;
  overflow: hidden;
}

.organizations__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  margin-bottom: 24px;
}

.organizations__header h2 {
  margin: 0 0 8px;
  color: var(--brand-graphite,#313b48);
  font-size: 26px;
  font-weight: 700;
  line-height: 1.2;
}

.organizations__header p {
  margin: 0;
  color: #64748b;
}

.organizations__controls {
  display: flex;
  gap: 8px;
}

.organizations__controls button {
  width: 40px;
  height: 40px;
  border: 1px solid #d5e0eb;
  border-radius: 50%;
  background: #fff;
  color: #173b60;
  font-size: 26px;
  cursor: pointer;
}

.organizations__controls button:disabled {
  opacity: 0.35;
  cursor: default;
}

.organizations__viewport {
  overflow: hidden;
}

.organizations__track {
  display: flex;
  align-items: stretch;
  transition: transform 0.3s ease;
}

.organizations__item {
  display:flex;
  flex-shrink: 0;
  min-width: 0;
  padding: 6px;
  box-sizing: border-box;
}

.organizations__card {
  box-sizing: border-box;
  width:100%;
  min-height: 200px;
  height: 100%;
  padding: 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-start;
  gap: 12px;
  border: 1px solid #e1e8ef;
  border-radius: 12px;
  background: #fff;
  color: var(--brand-graphite,#313b48);
  text-align: center;
  text-decoration: none;
  transition: box-shadow 0.2s, border-color 0.2s;
}

.organizations__card:hover {
  border-color: var(--brand-orange,#ff6f15);
  box-shadow: 0 5px 18px rgb(23 59 96 / 8%);
}

.organizations__card img {
  width: 100%;
  max-width: 180px;
  height: 80px;
  object-fit: contain;
}

.organizations__placeholder {
  width: 80px;
  height: 80px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: var(--brand-gray-light,#f4f5f7);
  color: var(--brand-graphite,#313b48);
  font-size: 28px;
  font-weight: 700;
}

.organizations__card:has(img:only-child) { justify-content: center; padding: 12px; }
.organizations__card img:only-child { max-width: 100%; height: 150px; }
.organizations__name {
  font-size: 14px;
  line-height: 1.4;
  font-weight: 600;
  overflow-wrap:anywhere;
}

@media (max-width: 560px) {
  .organizations__header h2 {
    font-size: 22px;
  }

  .organizations__card {
    min-height: 180px;
  }
}
</style>
