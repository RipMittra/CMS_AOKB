/** Editor-neutral definitions. Existing blockRegistry.js remains the renderer registry. */
export const CORE_BLOCK_DEFINITIONS = Object.freeze({
  heading: {
    type: 'heading', title: 'Заголовок', category: 'content', acceptsChildren: false,
    defaults: { text: 'Новый заголовок', level: 'h2', align: 'left' },
    fields: [
      { path: 'text', label: 'Текст заголовка', control: 'text' },
      { path: 'level', label: 'Уровень заголовка', control: 'select', options: ['h1','h2','h3','h4','h5','h6'] },
      { path: 'align', label: 'Выравнивание текста', control: 'select', options: ['left','center','right','justify'] },
    ],
  },
  text: {
    type: 'text', title: 'Текстовый блок', category: 'content', acceptsChildren: false,
    defaults: { title: '', description: '' },
    fields: [
      { path: 'title', label: 'Заголовок', control: 'text' },
      { path: 'description', label: 'Текст', control: 'richtext' },
    ],
  },
  image: {
    type: 'image', title: 'Изображение', category: 'content', acceptsChildren: false,
    defaults: { src: '', alt: '', caption: '' },
    fields: [
      { path: 'src', label: 'Файл изображения', control: 'media' },
      { path: 'alt', label: 'Альтернативный текст', control: 'text' },
      { path: 'caption', label: 'Подпись', control: 'text' },
    ],
  },
  container: {
    type: 'container', title: 'Контейнер', category: 'layout', acceptsChildren: true,
    defaults: { layout: { mode: 'grid', columns: 2, gap: 16 }, columns: 2, gap: 16 },
    fields: [
      { path: 'columns', label: 'Колонки', control: 'number', min: 1, max: 4 },
      { path: 'gap', label: 'Расстояние (px)', control: 'number', min: 0, max: 96 },
    ],
  },
  infoTiles: {
    type: 'infoTiles', title: 'Информационные плитки', category: 'content', acceptsChildren: false,
    defaults: { title: '', description: '', items: [], searchable:false, filterable:false },
    fields: [
      { path: 'title', label: 'Заголовок', control: 'text' },
      { path: 'description', label: 'Описание', control: 'textarea' },
      { path: 'items', label: 'Карточки', control: 'collection' },
    ],
  },
})

export function getCoreBlockDefinition(type) {
  return CORE_BLOCK_DEFINITIONS[type] ?? null
}

export function getCoreBlockDefinitions() {
  return Object.values(CORE_BLOCK_DEFINITIONS)
}

export function createDefinedBlock(type, id) {
  const definition = getCoreBlockDefinition(type)
  if (!definition) throw new Error(`Unknown core block type: ${type}`)
  if (typeof id !== 'string' || !id.trim()) throw new Error('Block id must be non-empty')
  return {
    id,
    type,
    name: definition.title,
    schemaVersion: 1,
    settings: structuredClone(definition.defaults),
    ...(definition.acceptsChildren ? { children: [] } : {}),
  }
}

/** Validate only new core types. Other legacy types remain untouched. */
export function validateCoreBlock(block) {
  const definition = getCoreBlockDefinition(block?.type)
  if (!definition) return { valid: true, errors: [], recognized: false }
  const errors = []
  const settings = block.settings
  if (!settings || typeof settings !== 'object' || Array.isArray(settings)) {
    return { valid: false, errors: ['settings: expected object'], recognized: true }
  }
  if (block.children !== undefined && !definition.acceptsChildren) {
    errors.push('children: only container accepts nested blocks')
  }
  if (definition.acceptsChildren && block.children !== undefined && !Array.isArray(block.children)) {
    errors.push('children: expected array')
  }
  for (const field of definition.fields) {
    const value = settings[field.path]
    if (value === undefined || value === null) continue // legacy blocks may omit new fields
    if (field.control === 'number') {
      if (typeof value !== 'number' || !Number.isFinite(value) || value < field.min || value > field.max) {
        errors.push(`${field.path}: expected number from ${field.min} to ${field.max}`)
      }
    } else if (field.control === 'collection') {
      if (!Array.isArray(value)) errors.push(`${field.path}: expected array`)
    } else if (field.control === 'select') {
      if (!field.options.includes(value)) errors.push(`${field.path}: invalid option`)
    } else if (typeof value !== 'string') {
      errors.push(`${field.path}: expected string`)
    }
  }
  return { valid: errors.length === 0, errors, recognized: true }
}

/** Check the entire tree while preserving compatibility with legacy types. */
export function validateCoreBlocksInTree(blocks) {
  const errors = []
  function walk(nodes, path = 'blocks') {
    if (!Array.isArray(nodes)) { errors.push(`${path}: expected array`); return }
    nodes.forEach((block, index) => {
      const at = `${path}[${index}]`
      const result = validateCoreBlock(block)
      for (const error of result.errors) errors.push(`${at}: ${error}`)
      if (Array.isArray(block?.children)) walk(block.children, `${at}.children`)
    })
  }
  walk(blocks)
  return { valid: errors.length === 0, errors }
}
