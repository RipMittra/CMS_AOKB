import { boundedString } from './validation.js'
// Neutral contracts. `defaults` retains the historical core factory API;
// `createDefaults()` is the production editor's existing initial data.
export function validBasicSettings(settings) {
  return !!settings && typeof settings === 'object' && !Array.isArray(settings)
}

export function validHeadingSettings(settings) {
  return validBasicSettings(settings)
    && (!('text' in settings) || boundedString(settings.text, 1000))
    && (!('level' in settings) || ['h1','h2','h3','h4','h5','h6'].includes(settings.level))
}

export const BASIC_BLOCK_DEFINITIONS = Object.freeze({
  heading: {
    type: 'heading', title: 'Заголовок', category: 'content', acceptsChildren: false,
    description: 'Заголовок страницы или раздела',
    createDefaults: () => ({ text: 'Новый заголовок', level: 'h2', align: 'left' }),
    validateSettings: validHeadingSettings,
    rendererKey: 'heading', editorKey: 'heading',
    defaults: { text: 'Новый заголовок', level: 'h2', align: 'left' },
    fields: [
      { path: 'text', label: 'Текст заголовка', control: 'text' },
      { path: 'level', label: 'Уровень заголовка', control: 'select', options: ['h1','h2','h3','h4','h5','h6'] },
      { path: 'align', label: 'Выравнивание текста', control: 'select', options: ['left','center','right','justify'] },
    ],
  },
  text: {
    type: 'text', title: 'Текстовый блок', category: 'content', acceptsChildren: false,
    description: 'Заголовок и текст',
    createDefaults: () => ({ title: 'Текстовый блок', description: 'Введите текст для этого блока.', align: 'left' }),
    validateSettings: validBasicSettings,
    rendererKey: 'text', editorKey: 'text',
    defaults: { title: '', description: '' },
    fields: [
      { path: 'title', label: 'Заголовок', control: 'text' },
      { path: 'description', label: 'Текст', control: 'richtext' },
    ],
  },
  image: {
    type: 'image', title: 'Изображение', category: 'content', acceptsChildren: false,
    description: 'Изображение с подписью',
    createDefaults: () => ({ src: '', alt: '', caption: '', align: 'center' }),
    validateSettings: validBasicSettings,
    rendererKey: 'image', editorKey: 'image',
    defaults: { src: '', alt: '', caption: '' },
    fields: [
      { path: 'src', label: 'Файл изображения', control: 'media' },
      { path: 'alt', label: 'Альтернативный текст', control: 'text' },
      { path: 'caption', label: 'Подпись', control: 'text' },
    ],
  },
})
