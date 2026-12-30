<script setup>
import SiteBreadcrumbs from '~/components/site/SiteBreadcrumbs.vue'
import VisitorReviews from '../../components/site/VisitorReviews.vue'

useSeoMeta({ title: 'Отзывы | АОКБ' })
const { data: settings } = await useFetch('/api/public/reviews/settings/', { key: 'public-review-settings', retry: 0 })
if (settings.value?.placement && settings.value.placement !== '/about/reviews/') {
  await navigateTo({ path: settings.value.placement, hash: '#reviews' }, { redirectCode: 302 })
}
const { data: about } = await useFetch('/_cms-public/page', {
  query: { path: '/about/' }, key: 'reviews-parent', retry: 0, pick: ['title', 'path'],
})
const breadcrumbs = computed(() => [
  { title: 'Главная', path: '/' },
  ...(about.value ? [about.value] : []),
  { title: 'Отзывы' },
])
</script>

<template>
  <div class="section-body">
    <SiteBreadcrumbs :items="breadcrumbs" />
    <VisitorReviews :policy="settings?.policy" />
  </div>
</template>
