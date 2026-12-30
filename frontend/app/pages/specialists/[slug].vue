<script setup>
import { employeeListQuery } from '~/shared/breadcrumbs.js'
const route = useRoute()
const { data, error } = await useFetch('/api/public/employees/by-slug/', { query: { slug: route.params.slug }, retry: 0 })
if (error.value) throw createError({ statusCode: error.value.statusCode || 404, statusMessage: 'Профиль недоступен' })
const target = useRouter().resolve(data.value.path)
await navigateTo({ path: target.path, query: { ...employeeListQuery(route.query), ...target.query } }, { redirectCode: 301, replace: true })
</script>
<template><p>Переход к профилю сотрудника…</p></template>
