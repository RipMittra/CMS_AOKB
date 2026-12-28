<script setup>
import { computed } from 'vue'
const props = defineProps({ blockId: String, settings:{ type:Object, default:()=>({}) } })
const patientIcons = {
  'pv2-phone': 'i-tabler-phone',
  'pv2-staff': 'i-tabler-user-search',
  'pv2-directions': 'i-tabler-map-pin',
  'pv2-link-prevention': 'i-tabler-stethoscope',
  'pv2-link-pregnancy': 'i-tabler-baby-carriage',
  'pv2-link-rights': 'i-tabler-shield-check',
}
const icon = computed(() => Object.hasOwn(patientIcons, props.blockId) ? patientIcons[props.blockId] : null)
const url = computed(() => {
 const value = String(props.settings.url || '').trim()
 return /^(https?:\/\/|mailto:|tel:|\/(?!\/)|#)/i.test(value) ? value : undefined
})
</script>
<template>
  <component :is="url ? 'a' : 'span'" :href="url" class="content-button">
    <UIcon v-if="icon" :name="icon" mode="svg" :size="21" aria-hidden="true" />
    <span>{{ settings.text || 'Подробнее' }}</span>
  </component>
</template>
<style scoped>
.content-button > svg { flex: 0 0 22px; width: 22px; height: 22px; }
.content-button > span { min-width: 0; overflow-wrap: anywhere; }
</style>
