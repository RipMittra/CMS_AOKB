import { START_LOCATION } from 'vue-router'

// Nuxt normally waits one more animation frame after the new page is ready.
// For news this can expose the previous scroll offset on the new page.
export default defineNuxtPlugin((app) => {
  const router = useRouter()
  app.hook('app:mounted', () => {
    const fallback = router.options.scrollBehavior
    const isNews = path => /^\/news(?:\/|$)/.test(path)
    router.options.scrollBehavior = (to, from, saved) => {
      const archiveAnchor = /^\/news\/?$/.test(to.path) && /^#news-[\w-]+$/.test(to.hash)
      if (from === START_LOCATION || to.path === from.path ||
          !(isNews(to.path) || (isNews(from.path) && to.path === '/')) ||
          (to.hash && !archiveAnchor)) {
        return fallback?.(to, from, saved)
      }

      return new Promise(resolve => {
        app.hooks.hookOnce('page:loading:end', () => {
          if (router.currentRoute.value !== to) return resolve(false)
          if (saved) return resolve({ ...saved, behavior: 'instant' })
          const el = archiveAnchor && document.getElementById(to.hash.slice(1))
          if (el) {
            const top = parseFloat(getComputedStyle(el).scrollMarginTop) || 0
            return resolve({ el, top, behavior: 'instant' })
          }
          resolve({ left: 0, top: 0, behavior: 'instant' })
        })
      })
    }
  })
})
