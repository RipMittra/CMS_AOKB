<script setup>
defineProps({ settings: { type: Object, required: true } })
defineEmits(['update-setting', 'replace-settings'])
</script>
<template>
  <label>Название группы <input :value="settings.title ?? ''" @input="$emit('update-setting','title',$event.target.value)" /></label>
  <p v-if="settings.presentation === 'gallery'">Фотографии этой группы размещаются в колонках. Добавляйте и перемещайте изображения внутри неё через структуру страницы.</p>
  <p>Добавляйте дочерние блоки через «+» в структуре. Оформление соответствует выбранной компоновке.</p>
</template>
