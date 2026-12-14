import { boundedString } from './validation.js'
import { validBasicSettings } from './basic.js'

// The historical table tree check is deliberately separate from section fields.
export function validTable(settings) {
 const rows = settings?.rows
 return Array.isArray(rows) && rows.length >= 1 && rows.length <= 50 && Array.isArray(rows[0]) && rows[0].length >= 1 && rows[0].length <= 12 && rows.every(row => Array.isArray(row) && row.length === rows[0].length && row.every(cell => boundedString(cell, 10000)))
}

const tableDefaults = () => ({ rows: [['Заголовок 1','Заголовок 2'],['Значение','Значение']], header: true, caption: '' })
export function filterListItems(items, query = '') {
  const term = String(query).trim().toLocaleLowerCase('ru').replaceAll('ё','е')
  return (Array.isArray(items) ? items : []).filter(item => typeof item === 'string' && (!term || item.toLocaleLowerCase('ru').replaceAll('ё','е').includes(term)))
}
export const validListSettings = settings => validBasicSettings(settings)
  && (!('searchable' in settings) || typeof settings.searchable === 'boolean')
const legacyDefaults = () => ({ title: 'Новый блок', description: '' })
const define = (type, title, description, createDefaults = legacyDefaults, extra = {}) => Object.freeze({
  type, title, description, category: 'content', acceptsChildren: false,
  createDefaults, validateSettings: validBasicSettings,
  rendererKey: type, editorKey: type, ...extra,
})

export const UTILITY_BLOCK_DEFINITIONS = Object.freeze({
  list: define('list', 'Список', 'Маркированный и нумерованный список', () => ({
    title: 'Новый список', items: ['Первый пункт', 'Второй пункт'], listType: 'bullet',
  }), {validateSettings: validListSettings}),
  button: define('button', 'Кнопка / ссылка', 'Переход на страницу или контакт'),
  divider: define('divider', 'Разделитель', 'Горизонтальная линия'),
  table: define('table', 'Таблица', 'Строки, столбцы и заголовки', tableDefaults, {
    createLegacyDefaults: legacyDefaults,
    createCompatibleSettings: tableDefaults,
    treeValidation: Object.freeze({ validate: validTable, message: 'invalid table' }),
  }),
})
