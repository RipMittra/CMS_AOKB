const defaultServiceItems = Object.freeze([
  { id: 'service-1', icon: '📅', title: 'Запись на приём', text: 'Информация о порядке записи к специалистам' },
  { id: 'service-2', icon: '🏥', title: 'Отделения больницы', text: 'Структура и направления медицинской помощи' },
  { id: 'service-3', icon: '👩‍⚕️', title: 'Наши специалисты', text: 'Информация о врачах и медицинском персонале' },
  { id: 'service-4', icon: '📋', title: 'Пациентам', text: 'Полезная информация для посетителей больницы' },
].map(Object.freeze))

export function readServiceItems(settings = {}) {
  return Array.isArray(settings.items)
    ? settings.items.filter(item => item && typeof item === 'object' && !Array.isArray(item))
    : defaultServiceItems
}

export function serviceLink(value) {
  if (typeof value !== 'string' || /[\u0000-\u001f\u007f\\]/.test(value)) return ''
  const url = value.trim()
  if (/^\/(?!\/)|^#\S/.test(url)) return url
  if (!/^https?:\/\//i.test(url)) return ''
  try {
    const parsed = new URL(url)
    return parsed.username || parsed.password ? '' : parsed.href
  } catch {
    return ''
  }
}
