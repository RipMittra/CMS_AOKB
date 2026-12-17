import { validBasicSettings } from './basic.js'

// Neutral composition contract: no Vue, store or rendering imports.
// These historical factories deliberately retain distinct serialized forms.
const content = (basic) => [...basic, 'employees', 'contactDirectory', 'contactMap']
const except = (types, excluded) => types.filter(type => !excluded.includes(type))
const legacyDefaults = () => ({ title: 'Новый блок', description: '' })
const containerDefaults = { layout: { mode: 'grid', columns: 2, gap: 16 }, columns: 2, gap: 16 }
const grid = columns => ({ layout: { columns, gap: 24 } })
const empty = () => []
export const validSectionSettings = settings => validBasicSettings(settings)
  && (!('collapsible' in settings) || typeof settings.collapsible === 'boolean')
const textImageChildren = id => [
  { id: `${id}-text`, type: 'text', name: 'Текст', settings: { description: 'Введите текст секции' } },
  { id: `${id}-image`, type: 'image', name: 'Изображение', settings: { src: '', alt: '' } },
]
const define = (type, title, description, columns, allowedChildren, options = {}) => {
  const createLayoutSettings = options.createLayoutSettings ?? (() => grid(columns))
  const createChildren = options.createChildren ?? empty
  return Object.freeze({
    type, title, description, category: 'layout', acceptsChildren: true, columns,
    // Direct historical settings API differs from the insertion factory.
    createDefaults: createLayoutSettings, createLegacyDefaults: legacyDefaults, createLayoutSettings, createChildren,
    validateSettings: validBasicSettings, allowedChildren,
    rendererKey: type, editorKey: type, renderMode: 'grid', ...options,
  })
}
export const COMPOSITE_BLOCK_DEFINITIONS = Object.freeze({
  container: define('container', 'Контейнер', 'Контейнер для размещения нескольких блоков.', 2,
    (basic, types) => [...content(basic), ...except(types, ['card','tabs','catalogEntry','catalogDetail'])], {
      defaults: containerDefaults,
      createDefaults: () => structuredClone(containerDefaults),
      fields: [
        { path: 'columns', label: 'Колонки', control: 'number', min: 1, max: 4 },
        { path: 'gap', label: 'Расстояние (px)', control: 'number', min: 0, max: 96 },
      ],
      createLegacyCoreSettings: () => ({ layout: 'grid', columns: 2, gap: 16 }),
    }),
  section: define('section', 'Секция', 'Группа блоков, расположенных в одной колонке.', 1,
    (basic, types) => ['infoTiles', 'serviceCatalog', ...content(basic), ...except(types, ['card','catalogEntry','catalogDetail'])], { validateSettings: validSectionSettings }),
  columns2: define('columns2', 'Две колонки', 'Область страницы с двумя колонками.', 2, basic => basic),
  columns3: define('columns3', 'Три колонки', 'Область страницы с тремя колонками.', 3, basic => basic),
  textImage: define('textImage', 'Текст + изображение', 'Сочетание текстового блока и изображения.', 2,
    () => ['text','image'], { createChildren: textImageChildren }),
  cardGroup: define('cardGroup', 'Группа карточек', 'Сетка карточек с одинаковой структурой.', 3, () => ['card']),
  card: define('card', 'Карточка', 'Карточка для заголовка, текста, изображения и ссылки.', 1,
    () => ['image','heading','text','button'], {
      createLayoutSettings: () => ({ ...grid(1), backgroundColor: '#F4F5F7', borderRadius: 12, padding: 20 }),
    }),
  tabs: define('tabs', 'Вкладки', 'Переключаемые вкладки с отдельным содержимым.', 1,
    () => ['section'], { renderMode: 'tabs' }),
})

export function createCompositeLayout(type, id) {
  const contract = COMPOSITE_BLOCK_DEFINITIONS[type]
  return { id, type, name: contract.title, schemaVersion: 1,
    settings: contract.createLayoutSettings(), children: contract.createChildren(id) }
}
