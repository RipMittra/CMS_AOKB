export const durations = { success: 3000, info: 5000, warning: 7000, error: 0 }
export function enqueue(items, item) {
  if (!item.message || items.some(x => x.type === item.type && x.message === item.message)) return items
  return [...items, item]
}
export function apiErrorMessage(status, data) {
  const fallback = {400:'Проверьте правильность заполнения полей.',401:'Срок действия сессии истёк. Войдите повторно.',403:'Недостаточно прав для выполнения действия.',404:'Запись не найдена.',409:'Конфликт изменений. Проверьте данные.',413:'Размер файла превышает допустимый.',429:'Слишком много запросов. Повторите попытку позже.'}
  if (status >= 500) return 'Внутренняя ошибка сервера. Повторите попытку позже.'
  const message = data?.error?.message || data?.detail || data?.message
  return typeof message === 'string' && message.trim() ? message : fallback[status] || `Ошибка запроса (${status}).`
}
