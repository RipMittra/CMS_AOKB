<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { uploadVideo } from '../../../api/media.js'

const props = defineProps({ block: { type: Object, required: true } })
const emit = defineEmits(['change'])
const title = ref('')
const busy = ref(false)
const message = ref('')
let active = true
onBeforeUnmount(() => { active = false })

async function addVideo(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  const name = title.value.trim()
  if (!file || busy.value || !name) return
  const duplicate = () => props.block.children.some(card =>
    card.settings?.title?.trim().toLowerCase() === name.toLowerCase())
  if (duplicate()) {
    message.value = 'Видеоролик с таким названием уже есть в галерее.'
    return
  }
  if (file.size > 512 * 1024 * 1024 || !/\.mp4$/i.test(file.name)) {
    message.value = 'Выберите файл MP4 размером до 512 МБ.'
    return
  }
  busy.value = true
  message.value = 'Видео загружается. Оставьте настройки открытыми.'
  try {
    const asset = await uploadVideo(file)
    if (!active) return
    if (!asset?.url || duplicate()) throw new Error('Не удалось добавить карточку. Проверьте галерею.')
    const id = 'about-video-file-' + asset.id
    const card = {
      id, type: 'card', name, settings: { title: name, presentation: 'shortcut' },
      children: [
        { id: id + '-heading', type: 'heading', name: 'Заголовок', settings: { text: name, level: 'h3' } },
        { id: id + '-link', type: 'button', name: 'Смотреть видео', settings: { text: 'Смотреть видео', url: asset.url } },
      ],
    }
    emit('change', { ...props.block, children: [...props.block.children, card] })
    title.value = ''
    message.value = 'Карточка добавлена. Сохраните черновик. На сайте она появится после публикации страницы.'
  } catch (error) {
    message.value = error.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <fieldset :disabled="busy">
    <legend>Добавить видео</legend>
    <label>Название видео
      <input v-model="title" maxlength="150" placeholder="Например, 75 лет АОКБ" />
    </label>
    <label>Загрузить MP4 до 512 МБ
      <input type="file" accept=".mp4,video/mp4" :disabled="!title.trim()" @change="addVideo" />
    </label>
    <p role="status">{{ message }}</p>
  </fieldset>
</template>

<style scoped>
fieldset { min-width: 0; margin: 0 0 1rem; border: 1px solid #ccd9e2; border-radius: 8px; }
label { display: grid; gap: .4rem; margin-top: .75rem; }
input { min-width: 0; width: 100%; box-sizing: border-box; }
</style>
