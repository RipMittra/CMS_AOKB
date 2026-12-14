<script setup>
import { usePageBuilder } from '~/composables/usePageBuilder'
import PageRenderer from '~/components/rendering/PageRenderer.vue'

const { blocks } = usePageBuilder('centers')
</script>

<template>
  <PageRenderer :blocks="blocks" />
</template>