<script setup>
import { MglMap, MglMarker, MglPopup, MglNavigationControl } from '@indoorequal/vue-maplibre-gl'
import { setWorkerUrl } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import 'maplibre-gl/dist/maplibre-gl.css'
import { hospitalMapPlaces, perinatalPlace } from '~/shared/hospitalMap.js'
import { siteContactPresentation } from '~/shared/contactDirectory.js'

setWorkerUrl(workerUrl)
const props = defineProps({ opc: Boolean, places: { type: Array, required: true } })
// Frame the hospital buildings independently of the markers available on the map.
const [hospital, osp] = hospitalMapPlaces
const campusBounds = props.opc ? [
  [perinatalPlace.coordinates[0] - 0.0016, hospital.coordinates[1]],
  [osp.coordinates[0], perinatalPlace.coordinates[1] + 0.0003],
] : [
  [hospital.coordinates[0] - 0.00042, hospital.coordinates[1]],
  [osp.coordinates[0], osp.coordinates[1] + 0.00008],
]
const fitOptions = { padding: 45, maxZoom: 16, duration: 0 }
const config = useRuntimeConfig()
const published = usePublishedContacts()
const contacts = computed(() => siteContactPresentation(published.data.value).contacts)
const selected = ref(null)
const failed = ref(false)
const surface = ref(null)
let map, observer
let lastRightClick = null
let canvasContainer
function rightClick(event) {
  if (event.button !== 2 || event.target !== map?.getCanvas()) return
  const now = performance.now()
  if (lastRightClick && now - lastRightClick.time <= 400
    && Math.hypot(event.clientX - lastRightClick.x, event.clientY - lastRightClick.y) <= 8) {
    const bounds = map.getCanvas().getBoundingClientRect()
    map.zoomTo(map.getZoom() - 1, {
      around: map.unproject([event.clientX - bounds.left, event.clientY - bounds.top]),
      duration: 200,
    })
    lastRightClick = null
  } else {
    lastRightClick = { time: now, x: event.clientX, y: event.clientY }
  }
}
function preventCanvasMenu(event) {
  if (event.target === map?.getCanvas()) event.preventDefault()
}
const style = {
  version: 8,
  sources: { osm: { type: 'raster', tiles: [config.public.mapTileUrl], tileSize: 256, maxzoom: 19,
    attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors' } },
  layers: [{ id: 'osm', type: 'raster', source: 'osm' }],
}
function ready(event) {
  map = event.map
  failed.value = false
  canvasContainer = map.getCanvasContainer()
  canvasContainer.addEventListener('pointerup', rightClick)
  canvasContainer.addEventListener('contextmenu', preventCanvasMenu)
  observer = new ResizeObserver(() => {
    if (!surface.value?.clientWidth || !surface.value?.clientHeight) return
    map.resize()
    if (!selected.value) map.fitBounds(campusBounds, fitOptions)
  })
  observer.observe(surface.value)
}
onBeforeUnmount(() => {
  observer?.disconnect()
  canvasContainer?.removeEventListener('pointerup', rightClick)
  canvasContainer?.removeEventListener('contextmenu', preventCanvasMenu)
})
</script>

<template>
  <div ref="surface" class="hospital-map" :aria-label="`Карта проезда – ${places.map(item => item.name).join(', ')}`" @keydown.esc="selected = null">
    <MglMap :map-style="style" :bounds="campusBounds"
      :fit-bounds-options="fitOptions" :scroll-zoom="false" :drag-rotate="false" :attribution-control="{ compact: false }"
      @map:load="ready" @map:error="failed = true" @map:movestart="selected = null">
      <MglNavigationControl position="top-left" :show-compass="false" />
      <MglMarker v-for="place in places" :key="place.id" :coordinates="place.coordinates">
        <template #marker>
          <button class="hospital-marker" type="button" :aria-label="`${place.name}: ${place.address}. Показать контакты`"
            :aria-expanded="selected?.id === place.id" @click.stop="selected = place">
            <UIcon name="i-tabler-map-pin" :size="24" mode="svg" aria-hidden="true" />
          </button>
        </template>
      </MglMarker>
      <template v-for="place in places" :key="`popup-${place.id}`">
      <MglPopup v-if="selected?.id === place.id" :coordinates="place.coordinates" :offset="24" max-width="300px" @close="selected?.id === place.id && (selected = null)">
        <div class="hospital-popup">
          <h3>{{ place.name }}</h3>
          <p>{{ place.address }}</p>
          <p class="hospital-popup-label">Общие контакты больницы</p>
          <ul v-if="contacts.length">
            <li v-for="contact in contacts" :key="`${contact.label}-${contact.phoneLink}`">
              <span>{{ contact.label }}</span>
              <a :href="`tel:${contact.phoneLink}`">{{ contact.phone }}</a>
            </li>
          </ul>
          <a href="/contacts/">Все контакты больницы</a>
        </div>
      </MglPopup>
      </template>
    </MglMap>
    <p v-if="failed" class="map-error" role="status">Не удалось загрузить часть карты. Адреса и ссылка на OpenStreetMap доступны рядом.</p>
  </div>
</template>

<style scoped>
.hospital-map { position:relative; width:100%; height:100%; min-height:inherit; }
.hospital-map :deep(.maplibregl-map) { overflow:visible; }
.hospital-map :deep(.maplibregl-canvas-container) { position:absolute; inset:0; overflow:hidden; border-radius:14px; }
.hospital-map :deep(.maplibregl-popup) { z-index:5; }
.hospital-map :deep(.maplibregl-popup-content) { padding: 12px; border-radius: 12px; box-shadow: 0 8px 28px #313b4833; }
.hospital-map :deep(.maplibregl-popup-close-button) { position: absolute; top: 6px; right: 6px; display: grid; place-items: center; width: 32px; height: 32px; padding: 0; border: 0; border-radius: 6px; background: #f4f5f7; color: #313b48; font: 24px/1 Arial, sans-serif; cursor: pointer; }
.hospital-map :deep(.maplibregl-popup-close-button:hover) { background: #dbe0e8; }
.hospital-map :deep(.maplibregl-popup-close-button:focus-visible) { outline: 2px solid #a74400; outline-offset: 2px; }
.hospital-marker { display:grid; place-items:center; width:44px; height:44px; border:3px solid white; border-radius:50%; background:#a74400; color:white; box-shadow:0 2px 8px #313b4840; cursor:pointer; }
.hospital-marker:focus-visible { outline:3px solid #313b48; outline-offset:3px; }
.hospital-popup { padding:12px 8px; max-height:min(55dvh, 360px); overflow:auto; color:#313b48; font:14px/1.5 Montserrat,sans-serif; overflow-wrap:anywhere; }
.hospital-popup h3 { padding-right:32px; margin:0 0 8px; font-size:18px; font-weight:700; }
.hospital-popup p { margin:0 0 12px; }
.hospital-popup-label { color:#5f6b79; }
.hospital-popup ul { list-style:none; padding:0; margin:0 0 12px; }
.hospital-popup li { display:grid; gap:3px; margin-bottom:10px; }
.hospital-popup a { color:#a74400; text-decoration:underline; text-underline-offset:3px; }
.map-error { position:absolute; bottom:35px; left:8px; right:8px; background:white; padding:8px; font-size:12px; pointer-events:none; }
</style>

