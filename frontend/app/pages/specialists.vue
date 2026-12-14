<script setup>
import PublishedPage from '../components/rendering/PublishedPage.vue'
const route = useRoute()
definePageMeta({key: route => route.path})
</script>
<template><NuxtPage v-if="route.params.slug" /><PublishedPage v-else /></template>
