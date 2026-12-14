<script setup>
import SafeImage from '../../../ui/SafeImage.vue'
import { ref } from 'vue'
import { safeTileUrl } from '../../../../shared/blocks/infoTiles.js'
defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})
const viewer = ref(null)
function enlarge() { viewer.value?.showModal() }
function closeViewer() { viewer.value?.close() }
</script>

<template>
  <figure
    class="custom-image"
    :class="{ 'image-half': settings.displayWidth === 'half', 'image-full': settings.displayWidth === 'full' }"
    :style="{ textAlign: settings.align || 'center' }"
  >
    <button v-if="settings.src && settings.openOriginal && safeTileUrl(settings.src)" type="button" class="image-enlarge" @click="enlarge" :aria-label="'Увеличить изображение: ' + (settings.alt || 'изображение')">
      <SafeImage :src="settings.src" :alt="settings.alt || ''" />
      <span class="enlarge-hint">Увеличить</span>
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
    <dialog ref="viewer" class="image-viewer" :aria-label="settings.alt || 'Увеличенное изображение'" @click="event => { if (event.target === viewer) closeViewer() }">
      <button type="button" class="viewer-close" autofocus @click="closeViewer">Закрыть ×</button>
      <div class="viewer-scroll"><SafeImage v-if="settings.src && safeTileUrl(settings.src)" :src="settings.src" :alt="settings.alt || ''" /></div>
      <p v-if="settings.caption">{{ settings.caption }}</p>
    </dialog>
  </figure>
</template>

<style scoped>
.custom-image { margin: 0; }
.custom-image :deep(img) { display: inline-block; max-width:100%; height:auto; object-fit:contain; }
.image-enlarge {position:relative;display:block;width:100%;padding:0;border:0;background:transparent;cursor:zoom-in;color:inherit}
.image-enlarge:focus-visible {outline:2px solid #17679b;outline-offset:4px}
.enlarge-hint {position:absolute;right:8px;bottom:8px;padding:4px 8px;border-radius:4px;background:#fff;color:#313b48;font-size:12px;box-shadow:0 1px 5px #0002}
.image-viewer {width:min(1200px,94vw);max-width:94vw;max-height:92dvh;padding:16px;border:0;border-radius:10px;background:white;color:#313b48;box-sizing:border-box;text-align:left}
.image-viewer::backdrop {background:#162330c9}
.viewer-close {display:block;margin:0 0 12px auto;padding:10px 14px;border:1px solid #dbe0e8;border-radius:6px;background:white;color:inherit;cursor:pointer}
.viewer-scroll {overflow:auto;max-height:74dvh;text-align:center}
.custom-image .image-viewer :deep(img) {width:auto!important;height:auto!important;max-width:100%!important;max-height:none!important;border-radius:0;background:transparent}
.viewer-close:focus-visible {outline:2px solid #17679b;outline-offset:3px}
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
