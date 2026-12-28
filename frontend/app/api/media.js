import { getCsrfToken } from './index.js'

async function request(options, endpoint = '/api/media/') {
  const headers = options?.method === 'POST' ? { 'X-CSRFToken': await getCsrfToken() } : {}
  const response = await fetch(endpoint, { credentials:'same-origin', headers, ...options })
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new Error(data?.file?.join?.(' ') || data?.detail || `Ошибка медиатеки: ${response.status}`)
  return data
}
export const listDocuments = (offset = 0) => request(undefined, `/api/documents/?offset=${offset}`)
export function uploadDocument(file) {
  const body = new FormData()
  body.append('file', file)
  return request({ method: 'POST', body }, '/api/documents/')
}
export const listMedia = () => request()
export function uploadVideo(file) {
  const body = new FormData()
  body.append('file', file)
  return request({ method: 'POST', body }, '/api/videos/')
}
export function uploadImage(file, alt = '', caption = '') {
  const body = new FormData()
  body.append('file', file)
  body.append('alt', alt)
  body.append('caption', caption)
  return request({ method:'POST', body })
}
