<script setup>
import { usePageBuilder } from '~/composables/usePageBuilder'
import PageRenderer from '~/components/rendering/PageRenderer.vue'

const { data: blocks, status } = usePublishedContacts()
const localBlocks = import.meta.dev ? usePageBuilder('contacts').blocks : null
</script>

<template>
  <PageRenderer v-if="blocks" :blocks="blocks" />
  <ClientOnly v-else-if="localBlocks">
    <PageRenderer :blocks="localBlocks" />
  </ClientOnly>
  <main v-else class="container">
    <h1>Контакты АОКБ</h1>
    <p v-if="status === 'pending'" role="status">Загрузка контактов…</p>
    <p v-else>Подробные контакты сейчас недоступны. Телефоны и адрес больницы указаны в подвале.</p>
  </main>
</template>