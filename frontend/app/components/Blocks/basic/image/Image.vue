<script setup>
import SafeImage from '../../../ui/SafeImage.vue'
import { useImageViewer } from '../../../../composables/useImageViewer.js'
import { safeTileUrl } from '../../../../shared/blocks/infoTiles.js'
const props = defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
  galleryImages: Array,
  galleryIndex: { type: Number, default: -1 },
})
const { open, error } = useImageViewer()
function enlarge(event) {
  const image = event.currentTarget.querySelector('img')
  if (!image) return
  if (props.galleryImages && props.galleryIndex >= 0) {
    open(props.galleryImages, props.galleryIndex, event.currentTarget)
    return
  }
  open([{ src: props.settings.src, alt: props.settings.alt || props.settings.caption || 'Изображение' }], 0, event.currentTarget)
}
</script>

<template>
  <figure
    class="custom-image"
    :class="{ 'image-half': settings.displayWidth === 'half', 'image-full': settings.displayWidth === 'full' }"
    :style="{ textAlign: settings.align || 'center' }"
  >
    <button v-if="settings.src && settings.openOriginal && safeTileUrl(settings.src)" type="button" class="image-enlarge" @click="enlarge" :aria-label="'Увеличить изображение: ' + (settings.alt || 'изображение')">
      <SafeImage :src="settings.src" :alt="settings.alt || ''" />
      <span class="gallery-zoom" aria-hidden="true">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
          <circle cx="10" cy="10" r="7" />
          <path d="M15 15l6 6M7 10h6M10 7v6" />
        </svg>
      </span>
    </button>
    <SafeImage
      v-else-if="settings.src"
      :src="settings.src"
      :alt="settings.alt || ''"
    />
    <div v-else class="image-placeholder">
      Изображение пока не добавлено
    </div>
    <figcaption v-if="settings.caption" :style="{ color: settings.textColor, fontSize: settings.fontSize != null ? String(settings.fontSize) + 'px' : undefined }">
      {{ settings.caption }}
    </figcaption>
    <p v-if="error" role="alert">{{ error }}</p>
  </figure>
</template>

<style scoped>
.custom-image { margin: 0; }
.custom-image :deep(img) { display: inline-block; max-width:100%; height:auto; object-fit:contain; }
.image-enlarge {
  position: relative;
  display: inline-block;
  vertical-align: top;
  width: fit-content;
  max-width: 100%;
  padding: 0;
  border: 0;
  background: transparent;
  cursor: zoom-in;
  color: inherit;
}
.image-enlarge :deep(img) { display: block; }
.image-half .image-enlarge { width: 50%; }
.image-full .image-enlarge, .image-half .image-enlarge :deep(img) { width: 100%; }
.image-enlarge:focus-visible {outline:2px solid #17679b;outline-offset:4px}
.gallery-zoom {
  position: absolute;
  right: 10px;
  bottom: 10px;
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  color: white;
  background: rgb(25 35 46 / 72%);
  pointer-events: none;
}
.image-enlarge:is(:hover, :focus-visible) .gallery-zoom { background: var(--brand-orange-dark, #a74400); }
.image-half :deep(img) { width: 50%; max-height: none; }
.image-full :deep(img) { width: 100%; max-height: none; }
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
