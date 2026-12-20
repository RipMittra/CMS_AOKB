<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { listMedia, uploadImage } from '../../../api/media.js'

const props = defineProps({ source: String, alt: String, caption: String })
const emit = defineEmits(['select'])
const busy = ref(false)
const error = ref('')
const assets = ref([])
const libraryOpen = ref(false)
const libraryButton = ref(null)
let mounted = true
onBeforeUnmount(() => { mounted = false })

async function load(action) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try { await action() }
  catch (reason) { if (mounted) error.value = reason.message }
  finally { if (mounted) busy.value = false }
}

function openLibrary() {
  libraryButton.value?.focus()
  if (libraryOpen.value) return
  return load(async () => {
    const result = await listMedia()
    if (!mounted) return
    assets.value = result.results
    libraryOpen.value = true
  })
}
defineExpose({ openLibrary })

async function upload(event) {
  const input = event.target
  const file = input.files?.[0]
  if (!file) return
  const { source, alt, caption } = props
  await load(async () => {
    const asset = await uploadImage(file, alt ?? '', caption ?? '')
    if (mounted && props.source === source && props.alt === alt && props.caption === caption) emit('select', asset)
  })
  input.value = ''
}
</script>

<template>
  <div class="media-picker">
    <label>Загрузить изображение
      <input type="file" accept="image/jpeg,image/png,image/webp" :disabled="busy" @change="upload" />
    </label>
    <small>JPEG, PNG, WebP · до 10 МБ</small>
    <button ref="libraryButton" class="editor-button editor-button--compact" type="button" :disabled="busy" @click="openLibrary">Выбрать из медиатеки</button>
    <p v-if="busy" role="status">Загрузка…</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <div v-if="libraryOpen" class="media-grid">
      <button class="editor-button editor-button--compact" type="button" @click="libraryOpen = false; libraryButton?.focus()">Закрыть</button>
      <p v-if="!assets.length">Медиатека пуста.</p>
      <button v-for="asset in assets" :key="asset.id" class="editor-button editor-button--compact" type="button"
        @click="emit('select', asset); libraryOpen = false; libraryButton?.focus()">
        <img :src="asset.url" :alt="asset.alt" loading="lazy" />
        <span>{{ asset.original_name }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.media-picker { display:grid; gap:6px; }
.media-picker, .media-picker * { min-width:0; box-sizing:border-box; }
.media-picker input[type=file] { width:100%; max-width:100%; }
.media-grid { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:8px; max-height:360px; overflow:auto; }
.media-grid button { min-width:0; overflow-wrap:anywhere; flex-direction:column; }
.media-grid img { width:100%; height:70px; object-fit:contain; }
</style>
