<script setup>
import { hospitalMapUrl } from '~/shared/hospitalMap.js'
import { safeTileUrl } from '~/shared/blocks/infoTiles.js'
const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
const defaults = { title: 'Как добраться', buttonText: 'Найти адрес на карте', routeUrl: hospitalMapUrl }
const fields = { title: 'Заголовок блока', buttonText: 'Текст кнопки', routeUrl: 'Ссылка кнопки' }
const invalidUrl = computed(() => Boolean(props.settings.routeUrl && !safeTileUrl(props.settings.routeUrl)))
</script>
<template>
  <label v-for="(label, key) in fields" :key="key">{{ label }}
    <input :value="key === 'routeUrl' ? (settings[key] || defaults[key]) : (settings[key] ?? defaults[key])"
      type="text" maxlength="2048"
      @input="emit('update-setting', key, $event.target.value)" />
  </label>
  <p v-if="invalidUrl" role="alert">Укажите ссылку http://, https:// или путь страницы, начинающийся с /. Некорректная ссылка скрывает кнопку.</p>
  <p>Пустая ссылка использует OpenStreetMap. Адреса и маркеры АОКБ, ОСП и ОПЦ настроены автоматически. Изменения текстов сохраняются в черновике страницы и появляются на сайте после её публикации.</p>
</template>

