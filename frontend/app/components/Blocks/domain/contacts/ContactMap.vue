<script setup>
import HospitalMap from './HospitalMap.client.vue'
import { hospitalMapPlaces, hospitalMapUrl, perinatalPlace } from '~/shared/hospitalMap.js'
import { safeTileUrl } from '~/shared/blocks/infoTiles.js'
const props = defineProps({ settings: { type: Object, required: true } })
const titleId = useId()
const opc = inject('contactMapOpc', ref(false))
const places = [...hospitalMapPlaces, perinatalPlace]
const routeUrl = computed(() => {
  const custom = props.settings.routeUrl?.trim()
  if (custom && custom !== hospitalMapUrl) return safeTileUrl(custom)
  if (!opc.value) return hospitalMapUrl
  const [lon, lat] = perinatalPlace.coordinates
  return `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=18/${lat}/${lon}`
})
</script>
<template>
  <section class="map-block" :aria-labelledby="titleId">
    <div class="contact-map with-map">
      <div class="map-copy">
        <h2 :id="titleId">{{ settings.title ?? 'Как добраться' }}</h2>
        <p v-for="place in (opc ? [perinatalPlace] : hospitalMapPlaces)" :key="place.id" class="map-address">
          <span class="map-pin" aria-hidden="true"><UIcon name="i-tabler-map-pin" :size="20" mode="svg" /></span>
          <span>{{ place.name }}: {{ place.address }}</span>
        </p>
        <a v-if="routeUrl" class="map-route" :href="routeUrl" target="_blank" rel="noopener noreferrer">
          {{ settings.buttonText ?? 'Найти адрес на карте' }} <UIcon name="i-tabler-arrow-right" :size="20" mode="svg" aria-hidden="true" />
        </a>
      </div>
      <div class="map-surface">
        <div class="map-canvas">
          <ClientOnly><HospitalMap :key="opc ? 'opc' : 'hospital'" :places="places" :opc="opc" /><template #fallback><div class="map-placeholder">Загрузка карты…</div></template></ClientOnly>
        </div>
      </div>
    </div>
  </section>
</template>
<style scoped>
.map-block { container-type: inline-size; position: relative; }
.map-block:has(.maplibregl-popup) { z-index: 25; }
.contact-map {
  display: grid;
  overflow: visible;
  border: 1px solid #dbe0e8;
  border-radius: 20px;
  background: radial-gradient(ellipse at 0 100%, #fff0e5, transparent 65%), #fff;
  color: #313b48;
  box-shadow: 0 8px 24px rgb(49 59 72 / 8%);
}
.with-map { grid-template-columns: minmax(0, 2fr) minmax(0, 3fr); }
.map-copy { align-self: center; min-width: 0; padding: clamp(24px, 3vw, 36px); }
.map-copy::before {
  display: block;
  width: 44px;
  height: 4px;
  margin-bottom: 16px;
  border-radius: 4px;
  background: #ff6f15;
  content: '';
}
.map-copy h2 { margin: 0 0 16px; font-size: clamp(28px, 4vw, 50px); font-weight: 750; line-height: 1.12; overflow-wrap: anywhere; }
.map-address { display: flex; align-items: center; gap: 10px; margin: 0 0 18px; overflow-wrap: anywhere; }
.map-pin {
  display: grid;
  flex: 0 0 36px;
  width: 36px;
  height: 36px;
  place-items: center;
  border-radius: 50%;
  color: #a74400;
  background: #fff0e5;
}
.map-route { display: inline-flex; align-items: center; gap: 10px; min-height: 44px; padding: 8px 14px; border-radius: 10px; background: #ff6f15; color: #171c23; font-weight: 700; }
.map-route:is(:hover, :focus-visible) { background: #ff984f; }
.map-route:focus-visible { outline: 3px solid #313b48; outline-offset: 3px; }
.map-surface {
  display: grid;
  min-width: 0;
  min-height: 440px;
  margin: 12px;
  overflow: visible;
  border: 1px solid #dbe0e8;
  border-radius: 14px;
  background: #f4f5f7;
}

.map-surface:focus-within { outline: 2px solid #a74400; }
@media (prefers-reduced-motion: no-preference) {
  .map-route { transition: background-color 180ms ease; }
  .map-route svg { flex: none; transition: transform 180ms ease; }
  .map-route:is(:hover, :focus-visible) svg { transform: translateX(3px); }
  .map-address:hover .map-pin svg,
  .map-copy:has(.map-route:focus-visible) .map-pin svg { animation: map-pin-hop 360ms ease-out; }
}
@keyframes map-pin-hop {
  45% { transform: translateY(-4px); }
}
@container (max-width: 900px) {
  .with-map { grid-template-columns: minmax(0, 1fr); }
  .map-copy h2 { font-size: clamp(26px, 4vw, 42px); } .map-copy { padding-bottom: 20px; } .map-surface { margin-top: 0; }
  .map-surface { min-height: 420px; }
}
@container (max-width: 640px) {
  .map-surface { min-height: 360px; }
}
@media (max-width: 680px) {
  .with-map { grid-template-columns: minmax(0, 1fr); }
  .map-surface { min-height: 360px; }
}

.map-surface { position:relative; isolation:isolate; }
.map-surface:has(.maplibregl-popup) { z-index: 1; }


.map-canvas { height:100%; min-height:inherit; } .map-placeholder { display:grid; place-items:center; min-height:inherit; } </style>


