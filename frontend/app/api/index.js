import { apiErrorMessage } from '../shared/notificationQueue.js'
const API_BASE_URL = '/api'

// Получение значения cookie
function getCookie(name) {
  const cookies = (typeof document === 'undefined' ? '' : document.cookie).split(';')

  for (const cookie of cookies) {
    const [key, ...value] = cookie.trim().split('=')

    if (key === name) {
      return decodeURIComponent(value.join('='))
    }
  }

  return null
}

// Получение CSRF-токена от Django
export async function getCsrfToken() {
  const response = await fetch(`${API_BASE_URL}/auth/csrf/`, {
    method: 'GET',
    credentials: 'include',
  })

  if (!response.ok) {
    throw new Error(`Ошибка получения CSRF-токена: ${response.status}`)
  }

  const data = await response.json()

  return data.csrfToken
}

// Универсальный запрос к Backend
export async function apiRequest(endpoint, options = {}) {
  const method = (options.method || 'GET').toUpperCase()

  const headers = {
    ...(typeof FormData !== 'undefined' && options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
    ...options.headers,
  }

  // CSRF-защита для изменяющих запросов
  if (!['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes(method)) {
    let csrfToken = getCookie('csrftoken')

    if (!csrfToken) {
      csrfToken = await getCsrfToken()
    }

    if (csrfToken) {
      headers['X-CSRFToken'] = csrfToken
    }
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    method,
    credentials: 'include',
    headers,
  }).catch(error => {
    if (error.name === 'AbortError') throw error
    throw new Error('Не удалось установить соединение с сервером.')
  })

  // Обработка пустого ответа
  if (response.status === 204) {
    return null
  }

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    const message = apiErrorMessage(response.status, data)

    const error = new Error(message)
    error.status = response.status
    error.code = data?.error?.code
    error.details = data?.error?.details
    throw error
  }

  if (data && typeof data === 'object' && !Array.isArray(data) && response.headers.get('Idempotency-Replayed') === 'true') data.replayed = true
  return data
}

// Проверка доступности Backend
export function checkApiHealth() {
  return apiRequest('/health/')
}
