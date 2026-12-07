const BLOCK_INSERTION_HINTS = Object.freeze({
  page: 'Нажатие добавит блок в конец страницы; новый блок сразу выделится для настройки.',
  catalog: 'Нажатие добавит запись в каталог и выделит её для настройки.',
  center: 'Нажатие добавит блок в описание выбранного центра.',
  department: 'Нажатие добавит блок в описание выбранного отделения.',
  centerDepartments: 'Нажатие добавит отделение в выбранный центр.',
})

export const EDITOR_TOOLTIPS = Object.freeze({
  dragHandle: 'Перетащите, чтобы изменить порядок блока.',
  blockActions: 'Открыть дополнительные действия с блоком.',
})

export function getBlockInsertionHint({ inCatalog, parentType, itemsOnly, parentTitle } = {}) {
  if (!inCatalog) return BLOCK_INSERTION_HINTS.page
  if (parentType === 'catalog') return BLOCK_INSERTION_HINTS.catalog
  if (parentType === 'catalogEntry' && itemsOnly) return BLOCK_INSERTION_HINTS.centerDepartments
  if (parentType === 'catalogEntry') return BLOCK_INSERTION_HINTS.center
  if (parentType === 'catalogDetail') return BLOCK_INSERTION_HINTS.department
  return `Нажатие добавит блок внутрь «${parentTitle || 'выбранной области'}».`
}
