<script setup>
import { ref,watch } from 'vue'
const props=defineProps({src:String,eager:Boolean,alt:{type:String,default:''}})
const failed=ref(false)
watch(()=>props.src,()=>{failed.value=false})
</script>
<template><div class="safe-media"><img v-if="src && !failed" :src="src" :alt="alt" :loading="eager ? 'eager' : 'lazy'" @error="failed=true" /><div v-else class="media-fallback" role="img" :aria-label="alt || 'Изображение недоступно'"><span aria-hidden="true">▧</span><span>Изображение недоступно</span></div></div></template>
<style scoped>.safe-media{max-width:100%}.safe-media img{max-width:100%;height:auto;max-height:650px;object-fit:contain;border-radius:10px}.media-fallback{min-height:160px;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:10px;padding:20px;background:linear-gradient(135deg,#f4f6f9,#e7ebf0);border:1px solid #dbe0e8;border-radius:10px;color:#617080;font-size:12px}.media-fallback>span:first-child{font-size:30px}</style>
