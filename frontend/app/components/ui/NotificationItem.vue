<script setup>
import { onMounted, onBeforeUnmount } from 'vue'
import { durations } from '../../shared/notificationQueue.js'
const props = defineProps({ item: { type: Object, required: true } })
const emit = defineEmits(['dismiss'])
const titles = { success:'Успешно', info:'Информация', warning:'Внимание', error:'Ошибка' }
const icons = { success:'i-tabler-circle-check', info:'i-tabler-info-circle', warning:'i-tabler-alert-triangle', error:'i-tabler-circle-x' }
let remaining = durations[props.item.type], timer, started
let hovered = false, focused = false
function pause(){ if(timer){clearTimeout(timer);timer=null;remaining=Math.max(0,remaining-(Date.now()-started))} }
function resume(){ if(!durations[props.item.type] || hovered || focused || timer) return; started=Date.now();timer=setTimeout(()=>emit('dismiss'),remaining) }
onMounted(resume);onBeforeUnmount(pause)
</script>
<template>
  <article class="cms-toast" :data-kind="item.type" :role="item.type === 'error' ? 'alert' : 'status'" @mouseenter="hovered=true;pause()" @mouseleave="hovered=false;resume()" @focusin="focused=true;pause()" @focusout="focused=$el.contains($event.relatedTarget);resume()">
    <UIcon :name="icons[item.type]" class="cms-toast-icon" />
    <div class="cms-toast-copy"><strong>{{ titles[item.type] }}</strong><p>{{ item.message }}</p></div>
    <button type="button" aria-label="Закрыть уведомление" @click="emit('dismiss')"><UIcon name="i-tabler-x" /></button>
  </article>
</template>
