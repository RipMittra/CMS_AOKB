import { boundedString } from './validation.js'
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
export function directorySourceUrl(value) {
  if (typeof value !== 'string' || /[\u0000-\u0020\u007f\\]/.test(value)) return undefined
  try {
    const url = new URL(value)
    return ['https:', 'http:'].includes(url.protocol) && !url.username && !url.password ? url.href : undefined
  } catch { return undefined }
}
export function validDirectoryLink(settings = {}) {
  if ('directoryPublishedRevision' in settings && (!settings.directoryId || !Number.isSafeInteger(settings.directoryPublishedRevision) || settings.directoryPublishedRevision < 1)) return false
  if ('directoryId' in settings || 'directoryRevision' in settings) {
    if (typeof settings.directoryId !== 'string' || !uuid.test(settings.directoryId) || !Number.isSafeInteger(settings.directoryRevision) || settings.directoryRevision < 1) return false
  }
  if ('hideUnitSummary' in settings && typeof settings.hideUnitSummary !== 'boolean') return false
  return ['unitSummary','unitHours','pageHours'].every(key => !(key in settings) || boundedString(settings[key], key === 'unitSummary' ? 1000 : 500))
}
