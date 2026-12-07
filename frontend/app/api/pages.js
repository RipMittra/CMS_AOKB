import { apiRequest } from './index.js'
export function setHomePage(id,data) { return apiRequest(`/cms/pages/${id}/set-home/`,{method:'POST',body:JSON.stringify(data)}) }

// Загрузка списка страниц
export function getPages() {
  return apiRequest('/cms/pages/')
}

// Получение одной страницы
export function getPage(id) {
  return apiRequest(`/cms/pages/${id}/`)
}

// Создание страницы
export function createPage(data) {
  return apiRequest('/cms/pages/', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

// Сохранение изменений страницы
export function updatePage(id, data) {
  return apiRequest(`/cms/pages/${id}/`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  })
}

// Публикация страницы
export function publishPage(id, data) {
  return apiRequest(`/cms/pages/${id}/publish/`, {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

// Снятие страницы с публикации
export function unpublishPage(id, data) {
  return apiRequest(`/cms/pages/${id}/unpublish/`, {
    method: 'POST',
    body: JSON.stringify(data),
  })
}