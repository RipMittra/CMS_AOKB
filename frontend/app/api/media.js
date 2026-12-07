async function request(options) {
  const response = await fetch('/api/media/', { credentials:'same-origin', ...options })
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new Error(data?.file?.join?.(' ') || data?.detail || `Ошибка медиатеки: ${response.status}`)
  return data
}
export const listMedia = () => request()
export function uploadImage(file, alt = '', caption = '') {
  const body = new FormData()
  body.append('file', file)
  body.append('alt', alt)
  body.append('caption', caption)
  return request({ method:'POST', body })
}
