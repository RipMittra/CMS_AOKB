import { useState } from '#app'
import { watch } from 'vue'
import { enqueue } from '../shared/notificationQueue.js'
export function useNotifications() {
  const items = useState('cms-notifications', () => [])
  const sequence = useState('cms-notification-sequence', () => 0)
  function add(type, message) {
    if (!import.meta.client || !message) return
    items.value = enqueue(items.value, { id: ++sequence.value, type, message: String(message) })
  }
  return { items, dismiss: id => { items.value = items.value.filter(x => x.id !== id) }, success: m => add('success',m), info: m => add('info',m), warning: m => add('warning',m), error: m => add('error',m) }
}
export function useNotificationSource(source, type = 'info') {
  const notify = useNotifications()
  watch(source, message => { if (message) {
    const kind = type === "info" && /^(Черновик сохранён|Изменения сохранены|Справочник опубликован|Меню опубликовано|Профиль опубликован|Услуга опубликована|Опубликовано|Новая страница создана|Блоки удалены)/i.test(message) ? "success" : type
    notify[kind](message)
  } })
}

// Keep validation and retry controls inline; surface transport failures as well.
export function useTransportErrorSource(source) {
  const notify = useNotifications()
  watch(source, message => {
    if (typeof message === 'string' && /^(Не удалось установить соединение|Внутренняя ошибка сервера|Срок действия сессии истёк)/.test(message)) notify.error(message)
  })
}
