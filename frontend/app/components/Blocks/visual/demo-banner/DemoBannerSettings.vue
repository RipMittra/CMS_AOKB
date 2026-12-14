<script setup>
import LinkPicker from '../../../ui/LinkPicker.vue'
import MediaPicker from '../../../builder/settings/MediaPicker.vue'
import { hospital, navigation } from '../../../../shared/siteNavigation.js'

defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
const update = (key, value) => emit('update-setting', key, value)
const booking = navigation.find(item => item.id === 'patients')?.groups
  .flatMap(group => group.links).find(link => link.title === 'Запись через Регистратуру28')?.to ?? ''
</script>

<template>
  <div class="editor-fields">
    <label>Заголовок <input :value="settings.title ?? hospital.name" maxlength="300" @input="update('title', $event.target.value)" /></label>
    <label>Уровень заголовка
      <select :value="settings.level ?? 'h1'" @change="update('level', $event.target.value)">
        <option v-for="level in 6" :key="level" :value="'h' + level">H{{ level }}</option>
      </select>
    </label>
    <label>Текст баннера <textarea :value="settings.description ?? 'Начните своё лечение сегодня'" maxlength="2000" @input="update('description', $event.target.value)" /></label>
    <label>Форма изображения
      <select :value="settings.shape ?? 'collage'" @change="update('shape', $event.target.value)">
        <option value="collage">Коллаж</option><option value="rectangle">Прямоугольник</option><option value="circle">Круг</option>
      </select>
    </label>
    <MediaPicker :source="settings.image" @select="update('image', $event.url)" />
    <button v-if="settings.image" type="button" class="editor-button" @click="update('image', '')">Вернуть исходное изображение</button>
    <label>Подпись первой ссылки <input :value="settings.primaryText ?? 'Приём и лечение'" maxlength="120" @input="update('primaryText', $event.target.value)" /></label>
    <LinkPicker label="Адрес первой ссылки" :model-value="settings.primaryUrl ?? booking" @update:model-value="update('primaryUrl', $event)" />
    <label>Подпись второй ссылки <input :value="settings.secondaryText ?? 'Всё о госпитализации'" maxlength="120" @input="update('secondaryText', $event.target.value)" /></label>
    <LinkPicker label="Адрес второй ссылки" :model-value="settings.secondaryUrl ?? '/services'" @update:model-value="update('secondaryUrl', $event)" />
  </div>
</template>
