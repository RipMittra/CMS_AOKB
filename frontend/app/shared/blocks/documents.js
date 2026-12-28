import { boundedString } from './validation.js'
import { safeTileUrl } from './infoTiles.js'

// Data-only pilot contract. No imports from Vue, editor, or renderer.
export const DOCUMENTS_DEFINITION = Object.freeze({
  type: 'documents',
  title: 'Документы',
  description: 'Список прикреплённых PDF-файлов',
  category: 'content',
  acceptsChildren: false,
  // Preserve the actual defaults emitted by the legacy factory, not new UI defaults.
  createDefaults: () => ({ title: 'Новый блок', description: '' }),
  validateSettings: validDocumentsSettings,
  rendererKey: 'documents',
  editorKey: 'documents',
})

// Match Django: absent items are optional, but null and extra item keys are invalid.
export function validDocumentsSettings(settings) {
  if (!settings || typeof settings !== 'object' || Array.isArray(settings)) return false
  const items = Object.hasOwn(settings, 'items') ? settings.items : []
  return (!('title' in settings) || boundedString(settings.title, 300))
    && Array.isArray(items) && items.length <= 100 && items.every(item =>
      item && typeof item === 'object' && !Array.isArray(item)
      && Object.keys(item).length === 2 && Object.hasOwn(item, 'title') && Object.hasOwn(item, 'url')
      && boundedString(item.title, 300) && boundedString(item.url, 2048))
}

// The same projection and URL safety used by the existing public Vue block.
export function visibleDocuments(settings = {}) {
  return (Array.isArray(settings.items) ? settings.items : [])
    .map(item => {
      const url = safeTileUrl(item?.url)
      const format = url.match(/\.(pdf|docx|rtf)(?:[?#]|$)/i)?.[1]?.toUpperCase() || 'Документ'
      return { title: item?.title, url, format, canDownload: url.startsWith('/media/') }
    })
    .filter(item => item.title && item.url)
}
