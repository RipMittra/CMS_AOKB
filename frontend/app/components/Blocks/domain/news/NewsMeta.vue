<script setup>
defineProps({ category: String, dateLabel: String, datetime: String })
</script>

<template>
  <div v-if="category || dateLabel" class="news-meta">
    <span v-if="category" class="news-topic">{{ category }}</span>
    <span v-if="category && dateLabel" aria-hidden="true">·</span>
    <time v-if="dateLabel" :datetime="datetime">{{ dateLabel }}</time>
  </div>
</template>

<style scoped>
.news-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 9px;
  margin-bottom: 12px;
  font-size: .9375rem;
  line-height: 1.5;
  color: #505d6b;
  overflow-wrap: anywhere;
}
.news-topic { color: var(--brand-orange-dark, #a74400); font-weight: 650; }
</style>
