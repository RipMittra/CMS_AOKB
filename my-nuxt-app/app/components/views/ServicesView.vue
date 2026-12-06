<script setup>
import { usePageBuilder } from '~/composables/usePageBuilder'
import PageRenderer from '~/components/PageRenderer.vue'

const { blocks } = usePageBuilder('services')
</script>

<template>
  <PageRenderer :blocks="blocks" />
</template>