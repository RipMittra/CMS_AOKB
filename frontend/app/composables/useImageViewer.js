import { onBeforeUnmount, ref } from 'vue'
import { safeTileUrl } from '../shared/blocks/infoTiles.js'

const viewerLabels = {
  'zoom-in': 'Увеличить', 'zoom-out': 'Уменьшить', 'one-to-one': 'Исходный размер',
  reset: 'Сбросить изменения', prev: 'Предыдущее изображение', next: 'Следующее изображение',
  'rotate-left': 'Повернуть влево', 'rotate-right': 'Повернуть вправо', close: 'Закрыть',
}

// Import only after a browser interaction: Viewer.js requires the DOM.
export function useImageViewer() {
  const error = ref('')
  let viewer = null
  let generation = 0
  let disposed = false
  let trigger = null

  function close() {
    generation++
    const current = viewer
    viewer = null
    current?.destroy()
  }

  async function open(entries, index = 0, opener = null) {
    if (typeof window === 'undefined' || disposed) return
    close()
    error.value = ''
    const images = entries.map((entry, originalIndex) => ({
      src: safeTileUrl(entry.src), alt: String(entry.alt || ''), originalIndex,
    })).filter(entry => entry.src)
    const initialViewIndex = images.findIndex(entry => entry.originalIndex === index)
    if (initialViewIndex < 0) return
    const request = generation
    trigger = opener
    try {
      const [{ api }] = await Promise.all([
        import('v-viewer'), import('viewerjs/dist/viewer.css'),
      ])
      if (disposed || request !== generation) return
      viewer = api({
        images: images.map(({ src, alt }) => ({ src, alt })),
        options: {
          className: 'aokb-viewer',
          ready(event) {
            const dialog = event.target.viewer?.viewer
            if (!dialog) return
            for (const [action, label] of Object.entries(viewerLabels)) {
              const control = dialog.querySelector('.viewer-' + action)
              if (!control) continue
              control.setAttribute('aria-label', label)
              control.title = label
            }
          },
          initialViewIndex, zIndex: 10000, backdrop: true,
          keyboard: true, focus: true, button: true, movable: true,
          zoomable: true, rotatable: true, scalable: false,
          navbar: images.length > 1, title: true, transition: false,
          toolbar: { zoomIn: 1, zoomOut: 1, oneToOne: 1, reset: 1,
            prev: images.length > 1 ? 1 : 0, play: 0,
            next: images.length > 1 ? 1 : 0, rotateLeft: 1, rotateRight: 1,
            flipHorizontal: 0, flipVertical: 0 },
          hidden() {
            if (request !== generation) return
            viewer = null
            if (trigger?.isConnected) trigger.focus({ preventScroll: true })
          },
        },
      })
    } catch {
      if (!disposed && request === generation) error.value = 'Не удалось открыть просмотр изображения. Попробуйте ещё раз.'
    }
  }

  onBeforeUnmount(() => { disposed = true; close(); trigger = null })
  return { open, error }
}
