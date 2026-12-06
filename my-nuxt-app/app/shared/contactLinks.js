export const DEFAULT_MAP_EMBED_URL = 'https://www.openstreetmap.org/export/embed?bbox=127.4967670440674%2C50.30096383050124%2C127.51685142517091%2C50.31165345938878&layer=mapnik'

export function phoneHref(value) {
  if (typeof value !== 'string' || !/^\+?[\d\s()-]+$/.test(value)) return undefined
  const digits = value.replace(/\D/g, '')
  if (digits.length !== 11 || !/^[78]/.test(digits)) return undefined
  return 'tel:+7' + digits.slice(1)
}

export function yandexMapUrl(value, kind) {
  if (typeof value !== 'string') return undefined
  try {
    const url = new URL(value)
    const path = kind === 'embed' ? '/map-widget/v1/' : '/maps/'
    if (url.origin !== 'https://yandex.ru' || url.username || url.password) return undefined
    if (!url.pathname.startsWith(path)) return undefined
    return url.href
  } catch {
    return undefined
  }
}

export function mapEmbedUrl(value) {
  if (typeof value !== 'string') return undefined
  try {
    const url = new URL(value)
    if (url.username || url.password) return undefined
    const isYandexWidget = url.origin === 'https://yandex.ru' && url.pathname.startsWith('/map-widget/v1/')
    const isOsmEmbed = url.origin === 'https://www.openstreetmap.org'
      && /^\/export\/embed(?:\.html)?$/.test(url.pathname)
    return isYandexWidget || isOsmEmbed ? url.href : undefined
  } catch {
    return undefined
  }
}
