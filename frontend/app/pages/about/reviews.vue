<script setup>
import VisitorReviews from '../../components/site/VisitorReviews.vue'

useSeoMeta({ title: 'Отзывы | АОКБ' })
const { data: settings } = await useFetch('/api/public/reviews/settings/', { key: 'public-review-settings', retry: 0 })
if (settings.value?.placement && settings.value.placement !== '/about/reviews/') {
  await navigateTo({ path: settings.value.placement, hash: '#reviews' }, { redirectCode: 302 })
}
</script>

<template>
  <VisitorReviews :policy="settings?.policy" />
</template>
