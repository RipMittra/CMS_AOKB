<script setup>
import { computed } from 'vue'
import { readServiceItems, serviceLink } from '../../../../shared/blocks/services.js'

const props = defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})

const services = computed(() => readServiceItems(props.settings).map(item => ({
  ...item,
  href: serviceLink(item.url),
})))
</script>

<template>
  <section class="services-block">
    <span class="eyebrow">НАВИГАЦИЯ ПО САЙТУ</span>
    <h2>{{ settings.title }}</h2>
    <p class="section-description">{{ settings.description }}</p>
    <div v-if="services.length" class="card-grid">
      <component
        :is="item.href ? 'a' : 'article'"
        v-for="(item, index) in services"
        :key="item.id ?? index"
        :href="item.href || undefined"
        class="info-card"
      >
        <span v-if="item.icon" class="card-icon" aria-hidden="true">{{ item.icon }}</span>
        <h3>{{ item.title || 'Раздел' }}</h3>
        <p v-if="item.text">{{ item.text }}</p>
        <span v-if="item.href" class="card-arrow" aria-hidden="true"><UIcon name="i-tabler-arrow-right" mode="svg" :size="16" aria-hidden="true" /></span>
      </component>
    </div>
  </section>
</template>

<style scoped>
.eyebrow { display: block; margin-bottom: 14px; color: #176b91; font-size: 12px; font-weight: bold; letter-spacing: 1.5px; }
h2 { margin: 0 0 10px; color: #173d59; font-size: 30px; font-weight: 400; line-height: 1.3; }
.section-description { max-width: 760px; margin: 0 0 22px; color: #627e93; }
.card-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 20px; margin-top: 28px; }
.info-card { padding: 22px; border: 1px solid #d6e2eb; border-radius: 8px; background: white; overflow-wrap: anywhere; }
a.info-card { color: inherit; text-decoration: none; }
a.info-card:hover, a.info-card:focus-visible { border-color: #176b91; }
a.info-card:hover h3, a.info-card:focus-visible h3 { text-decoration: underline; }
.card-icon { display: block; margin-bottom: 12px; font-size: 24px; }
.info-card h3 { margin: 0 0 8px; font-size: 16px; font-weight: bold; }
.info-card p { margin: 0; color: #627e93; font-size: 13px; }
.card-arrow { display: block; margin-top: 14px; color: #176b91; }
@media (max-width: 800px) { .card-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 520px) { .card-grid { grid-template-columns: 1fr; } }
</style>
