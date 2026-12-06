<script setup>
const props = defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})
</script>

<template>
  <section class="list-block">
    <h2 v-if="settings.title">{{ settings.title }}</h2>
    <ol v-if="settings.listType === 'number'" class="custom-list">
      <li v-for="(item, index) in settings.items ?? []" :key="index">
        {{ item }}
      </li>
    </ol>
    <ul v-else class="custom-list">
      <li v-for="(item, index) in settings.items ?? []" :key="index">
        {{ item }}
      </li>
    </ul>
  </section>
</template>

<style scoped>
h2 {
  margin: 0 0 10px;
  color: #173d59;
  font-size: 30px;
  font-weight: 400;
  line-height: 1.3;
}
.custom-list {
  margin: 0;
  padding-left: 28px;
  color: #627e93;
  list-style-position: outside;
}

ol.custom-list { list-style-type: decimal; }
ul.custom-list { list-style-type: disc; }
.custom-list li {
  margin-bottom: 8px;
  padding-left: 4px;
  overflow-wrap: anywhere;
}
</style>