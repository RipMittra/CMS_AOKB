<script setup>
import EmployeeSelectedProfile from '../components/Blocks/employees/EmployeeSelectedProfile.vue'
definePageMeta({ middleware: 'cms-preview', ssr: false })
useSeoMeta({ robots: 'noindex, nofollow' })
</script>
<template><ClientOnly><EmployeeSelectedProfile /></ClientOnly></template>
