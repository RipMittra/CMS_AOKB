<script setup lang="ts">
import { ref, toRef } from 'vue'
import { useEcgAnimation } from '~/composables/useEcgAnimation'
const props = defineProps<{ target: HTMLElement | null }>()
const emit = defineEmits<{ reveal: [count: number] }>()
const path = ref<SVGPathElement | null>(null)
const pulse = ref<SVGGElement | null>(null)
const pulseClip = ref<SVGRectElement | null>(null)
const head = ref<SVGPathElement | null>(null)
const fade = ref<SVGLinearGradientElement | null>(null)
const fieldActive = ref(false)
const maskId = useId()
const leadIn = 24
const segmentCount = 5
const segmentWidth = 200
const width = leadIn + segmentCount * segmentWidth
const loopStartX = leadIn + (segmentCount - 1) * segmentWidth
const fieldWidth = (width - loopStartX + 4) / (width + 8)
const beat = 'h48 q6 0 10 -5 t10 0 q4 5 8 5 h12 l7 9 11 -40 13 59 13 -28 h5 q6 0 12 -7 t12 0 q5 7 11 7 h28'
const geometry = `M0 40h${leadIn}${beat.repeat(segmentCount)}`
let length = 0
let revealed = 0
const introDuration = 3400
const loopDuration = 1900
let fadeComplete = false

useEcgAnimation(toRef(props, 'target'), elapsed => {
  if (!path.value || !pulse.value || !pulseClip.value || !head.value || !fade.value) return
  length ||= path.value.getTotalLength()
  // All five beats are translations of the same path; the lead-in is straight.
  const segmentLength = (length - leadIn) / segmentCount
  const loopStart = length - segmentLength
  const loopTime = Math.max(0, elapsed - introDuration)
  if (elapsed >= introDuration && !fieldActive.value) fieldActive.value = true
  const repeating = loopTime >= loopDuration
  const loopProgress = (loopTime % loopDuration) / loopDuration
  const entrySlope = loopStart / introDuration * loopDuration / segmentLength
  // Match the incoming speed at entry and the recurring speed at the end.
  const firstPass = loopProgress + (entrySlope - 1) * loopProgress * (1 - loopProgress) ** 2
  const distance = elapsed < introDuration
    ? elapsed / introDuration * loopStart
    : loopStart + segmentLength * (repeating ? loopProgress : firstPass)
  const finished = elapsed >= introDuration
    ? segmentCount - 1
    : Math.max(0, Math.floor((distance - leadIn) / segmentLength))
  if (finished > revealed) {
    revealed = finished
    emit('reveal', revealed)
  }
  const localDistance = repeating ? distance - loopStart : distance
  const tail = Math.min(localDistance, 28)
  const point = path.value.getPointAtLength(distance)
  const tailPoint = path.value.getPointAtLength(distance - tail)
  // Keep the entire bright tail ahead of the fade, including on steep peaks.
  if (!fadeComplete && distance > tail + 8) {
    const fadeStart = path.value.getPointAtLength(Math.max(0, distance - tail - 48)).x
    const fadeEnd = path.value.getPointAtLength(distance - tail - 8).x
    fadeComplete = repeating || fadeStart >= loopStartX
    fade.value.setAttribute('x1', String(fadeComplete ? loopStartX : fadeStart))
    fade.value.setAttribute('x2', String(fadeComplete ? loopStartX + 1 : fadeEnd))
  }
  // This path always advances in x. Clip it in SVG coordinates so the
  // non-scaling stroke cannot change the distance between the tail and head.
  pulseClip.value.setAttribute('x', String(tailPoint.x))
  pulseClip.value.setAttribute('width', String(Math.max(0, point.x - tailPoint.x)))
  head.value.setAttribute('d', `M${point.x} ${point.y}h.001`)
  const opacity = String(Math.min(1, localDistance / 12, (length - distance) / 20))
  pulse.value.setAttribute('opacity', opacity)
}, () => {
  pulse.value?.setAttribute('opacity', '0')
  fade.value?.setAttribute('x1', '-52')
  fade.value?.setAttribute('x2', '-4')
  fadeComplete = false
  emit('reveal', segmentCount - 1)
}, () => emit('reveal', 0))
</script>

<template>
  <div
    class="ecg-layout"
    :class="{ 'field-active': fieldActive }"
    :style="{ '--field-width': `${fieldWidth * 100}%`, '--mobile-ecg-width': `${100 / fieldWidth}%` }"
    aria-hidden="true"
  >
  <svg :viewBox="`-4 0 ${width + 8} 80`" class="ecg" preserveAspectRatio="none">
    <defs>
      <clipPath :id="`${maskId}-pulse`" clipPathUnits="userSpaceOnUse">
        <rect ref="pulseClip" width="0" height="80" />
      </clipPath>
      <linearGradient :id="`${maskId}-fade`" ref="fade" gradientUnits="userSpaceOnUse" x1="-52" x2="-4" y1="0" y2="0">
        <stop offset="0" stop-color="white" stop-opacity="0" />
        <stop offset="1" stop-color="white" />
      </linearGradient>
      <mask :id="maskId" maskUnits="userSpaceOnUse" x="-4" y="0" :width="width + 8" height="80" mask-type="alpha">
        <rect x="-4" :width="loopStartX + 4" height="80" :fill="`url(#${maskId}-fade)`" />
        <rect :x="loopStartX" :width="width - loopStartX + 4" height="80" fill="white" />
      </mask>
    </defs>
    <path ref="path" :d="geometry" class="ecg-track" :mask="`url(#${maskId})`" />
    <g ref="pulse" opacity="0">
      <path :d="geometry" class="ecg-pulse" :clip-path="`url(#${maskId}-pulse)`" />
      <path ref="head" class="ecg-head" />
    </g>
  </svg>
  </div>
</template>

<style scoped>
.ecg-layout {
  position: relative;
  min-width: 0;
  height: clamp(72px, 9vw, 108px);
}
.ecg-layout::before,
.ecg-layout::after {
  position: absolute;
  inset: 0 0 0 auto;
  width: var(--field-width);
  box-sizing: border-box;
  border-radius: 14px;
  opacity: 0;
  pointer-events: none;
  content: '';
}
.ecg-layout::before { background: var(--ecg-field, #fff0e5); }
.ecg-layout::after { border: 1px solid var(--ecg-frame, #f4a372); }
.field-active::before {
  opacity: 1;
  animation: ecg-field-tint 720ms ease-out both;
}
.field-active::after {
  opacity: 1;
  animation: ecg-frame-reveal 540ms ease-out both;
}
@keyframes ecg-field-tint {
  from { opacity: 0; background-color: var(--brand-white, #fff); }
  to { opacity: 1; background-color: var(--ecg-field, #fff0e5); }
}
@keyframes ecg-frame-reveal {
  from { opacity: 0; clip-path: inset(0 100% 0 0); }
  to { opacity: 1; clip-path: inset(0); }
}
.ecg {
  position: absolute;
  inset: 50% 0 auto auto;
  display: block;
  width: 100%;
  height: clamp(44px, 7vw, 76px);
  transform: translateY(-50%);
  z-index: 1;
}
.ecg path {
  fill: none;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: var(--ecg-line-width, 2);
  vector-effect: non-scaling-stroke;
}
.ecg-track { stroke: var(--ecg-track, #dfbba5); }
.ecg-pulse { stroke: var(--ecg-pulse, #f36b00); }
.ecg path.ecg-head { stroke: var(--ecg-pulse, #f36b00); stroke-width: 5px; }
@media (max-width: 650px) {
  .ecg-layout { height: 72px; overflow: hidden; border-radius: 14px; }
  .ecg-layout::before, .ecg-layout::after { width: 100%; }
  .ecg { width: var(--mobile-ecg-width); height: 48px; }
}
@media (prefers-reduced-motion: reduce) {
  .ecg-layout::before, .ecg-layout::after { opacity: 1; animation: none; }
}
</style>
