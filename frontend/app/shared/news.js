export const localNewsArchive = '/news/'
export const newsArchiveUrl = localNewsArchive

export const defaultNewsItems = [
  { id: '3411', category: 'Объявления', title: 'Внимание! Горячая линия!' },
  { id: '3413', category: 'Новости больницы', title: 'Заслуженный работник здравоохранения РФ' },
  { id: '3412', category: 'Профилактика', title: 'Неделя борьбы с сахарным диабетом' },
  { id: '3409', category: 'Профилактика', title: 'Неделя профилактики рака лёгких' },
  { id: '3386', category: 'Новости больницы', title: 'Врачи АОКБ одними из первых на ДВ занялись ревизионным эндопротезированием' },
  { id: '816', category: 'Новости больницы', title: 'Пациенты областной больницы могут обратиться к главному врачу из палаты' },
]

export function newsLink(value) {
  const url = typeof value === 'string' ? value.trim() : ''
  return /^(?:https?:\/\/[^/\s]+|\/(?![\/\\]))/i.test(url) && !/[\u0000-\u001f\u007f\\]/.test(url)
    ? url
    : undefined
}

const dateFormatter = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC',
})

function formatDate(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return ''
  const date = new Date(value)
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value
    ? dateFormatter.format(date)
    : ''
}

export function newsPublication(item) {
  const dateLabel = formatDate(item.date)
  const time = typeof item.time === 'string' && /^([01]\d|2[0-3]):[0-5]\d$/.test(item.time)
    ? item.time
    : ''
  return {
    dateLabel: dateLabel ? [dateLabel, time].filter(Boolean).join(', ') : '',
    datetime: dateLabel ? item.date + (time ? 'T' + time : '') : undefined,
    publicationOrder: dateLabel ? item.date + 'T' + (time || '00:00') : '',
  }
}

export function linkNewsPages(items) {
  return items.filter(item => item && typeof item === 'object').map((item, index, entries) => {
    const id = item.id
    const key = typeof id === 'string' && /^[a-z0-9_-]+$/i.test(id) &&
      entries.findIndex(entry => entry.id === id) === index
      ? 'article-' + id
      : 'entry-' + (index + 1)
    return { ...item, articleUrl: localNewsArchive + key + '/' }
  })
}
