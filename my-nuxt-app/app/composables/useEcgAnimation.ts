import { onBeforeUnmount, onMounted, watch, type Ref } from 'vue'

export function useEcgAnimation(
  target: Readonly<Ref<Element | null>>,
  draw: (elapsed: number) => void,
  reset: () => void,
  arm: () => void,
) {
  let observer: IntersectionObserver | undefined
  let motion: MediaQueryList | undefined
  let stopWatching: (() => void) | undefined
  let visible = false
  let elapsed = 0
  let previous: number | undefined
  let frame: number | undefined

  function pause() {
    if (frame !== undefined) cancelAnimationFrame(frame)
    frame = undefined
    previous = undefined
  }

  function sync() {
    if (motion?.matches) {
      pause()
      reset()
      return
    }
    if (!visible || document.hidden) {
      pause()
      return
    }
    if (frame === undefined) frame = requestAnimationFrame(tick)
  }

  function tick(now: number) {
    frame = undefined
    if (previous !== undefined) elapsed += now - previous
    previous = now
    draw(elapsed)
    sync()
  }

  onMounted(() => {
    motion = window.matchMedia('(prefers-reduced-motion: reduce)')
    motion.addEventListener('change', sync)
    document.addEventListener('visibilitychange', sync)
    if (!motion.matches && 'IntersectionObserver' in window) {
      arm()
      observer = new IntersectionObserver(([entry]) => {
        visible = Boolean(entry?.isIntersecting)
        sync()
      })
      stopWatching = watch(target, element => {
        observer?.disconnect()
        visible = false
        if (element) observer?.observe(element)
        sync()
      }, { immediate: true, flush: 'post' })
    }
    sync()
  })

  onBeforeUnmount(() => {
    pause()
    stopWatching?.()
    observer?.disconnect()
    motion?.removeEventListener('change', sync)
    document.removeEventListener('visibilitychange', sync)
  })
}
