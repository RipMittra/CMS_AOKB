<script setup>
import { computed } from 'vue'
const props = defineProps({ settings:{ type:Object, default:()=>({}) } })
const url = computed(() => {
 const value = String(props.settings.url || '').trim()
 return /^(https?:\/\/|mailto:|tel:|\/(?!\/)|#)/i.test(value) ? value : undefined
})
</script>
<template><a v-if="url" :href="url" class="content-button">{{ settings.text || 'Подробнее' }}</a><span v-else class="content-button">{{ settings.text || 'Подробнее' }}</span></template>
<style scoped>.content-button { display:inline-block; padding:12px 22px; background:#ff6f15; color:#313b48; border-radius:8px; text-decoration:none; font-weight:600; }</style>
