<script setup>
import SafeImage from '../../../ui/SafeImage.vue'
defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})
</script>

<template>
  <figure
    class="custom-image"
    :style="{ textAlign: settings.align || 'center' }"
  >
    <SafeImage
      v-if="settings.src"
      :src="settings.src"
      :alt="settings.alt || ''"
    />
    <div v-else class="image-placeholder">
      Изображение пока не добавлено
    </div>
    <figcaption v-if="settings.caption" :style="{ color: settings.textColor, fontSize: settings.fontSize != null ? String(settings.fontSize) + 'px' : undefined }">
      {{ settings.caption }}
    </figcaption>
  </figure>
</template>

<style scoped>
.custom-image { margin: 0; }
.custom-image :deep(img) { display: inline-block; }
.custom-image figcaption {
  margin-top: 10px;
  color: #627e93;
  font-size: 14px;
}
.image-placeholder {
  padding: 36px 16px;
  border: 1px dashed #b9cbd7;
  border-radius: 8px;
  background: #f6fbfe;
  color: #627e93;
}
</style>
