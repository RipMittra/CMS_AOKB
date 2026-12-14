<script setup>
import { usePageBuilder } from '~/composables/usePageBuilder'
import PageRenderer from '~/components/rendering/PageRenderer.vue'

const { blocks } = usePageBuilder('services')
</script>

<template>
  <PageRenderer :blocks="blocks" />
</template>