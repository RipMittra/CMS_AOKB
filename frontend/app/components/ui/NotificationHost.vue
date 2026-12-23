<script setup>
import { computed } from 'vue'
import { useNotifications } from '../../composables/useNotifications.js'
import NotificationItem from './NotificationItem.vue'
const { items, dismiss } = useNotifications()
const visible = computed(() => items.value.slice(0,3))
</script>
<template>
  <Teleport to="body">
    <TransitionGroup name="cms-toast" tag="div" class="cms-toast-host" aria-label="Уведомления">
      <NotificationItem v-for="item in visible" :key="item.id" :item="item" @dismiss="dismiss(item.id)" />
    </TransitionGroup>
  </Teleport>
</template>
