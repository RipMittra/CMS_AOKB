<script setup>
const route = useRoute()
const { data, error } = await useFetch('/api/public/employees/by-slug/', { query: { slug: route.params.slug }, retry: 0 })
if (error.value) throw createError({ statusCode: error.value.statusCode || 404, statusMessage: 'Профиль недоступен' })
await navigateTo(data.value.path, { redirectCode: 301, replace: true })
</script>
<template><p>Переход к профилю сотрудника…</p></template>
