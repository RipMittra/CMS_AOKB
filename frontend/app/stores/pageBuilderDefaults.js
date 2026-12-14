export { createId } from '../shared/blocks/ids.js'
import { normalizeHeroSettings } from '../shared/blocks/visual.js'
import { createContractDefaults, getBlockContract } from '../shared/blocks/definitions.js'

// Шаблоны и фабрики блоков. Формат данных сохранён без изменений.

// --------------------------------------------------
// Начальные блоки главной страницы
// --------------------------------------------------

const initialBlocks = [
  {
    id: '1',
    type: 'hero',
    name: 'Главный баннер',
    settings: {
      slides: [
        {
          id: 'hero-slide-1',
          title: 'Амурская областная клиническая больница',
          description:
            'Информация для пациентов, сведения о медицинских подразделениях и специалистах больницы.',
          mediaUrl: '',
          mediaType: 'image',
          showButton: true,
          buttonText: 'Подробнее',
          buttonUrl: '',
        },
      ],
      autoplay: true,
      intervalSeconds: 5,
    },
  },
  {
    id: '2',
    type: 'services',
    name: 'Полезные разделы',
    settings: {
      title: 'Полезные разделы',
      description: 'Выберите интересующий вас раздел.',
    },
  },
  {
    id: '3',
    type: 'news',
    name: 'Новости',
    settings: {
      title: 'Новости и объявления',
      description: 'Информационный раздел медицинской организации.',
    },
  },
  {
    id: '4',
    type: 'contacts',
    name: 'Контакты',
    settings: {
      title: 'Контактная информация',
      description:
        'Здесь размещаются официальный адрес, телефоны и график работы.',
    },
  },
]

// --------------------------------------------------
// Начальные страницы
// --------------------------------------------------

export function copyBlocks(blocks) {
  return JSON.parse(JSON.stringify(blocks))
}

export const initialPages = [
  {
    id: 'home',
    title: 'Главная',
    blocks: copyBlocks(initialBlocks),
  },
  {
    id: 'centers',
    title: 'Центры',
    blocks: copyBlocks(initialBlocks),
  },
  {
    id: 'services',
    title: 'Услуги',
    blocks: copyBlocks(initialBlocks),
  },
  {
    id: 'about',
    title: 'О больнице',
    blocks: [
      {
        id: 'about-1',
        type: 'heading',
        name: 'Заголовок',
        settings: {
          text: 'О больнице',
          level: 'h1',
          align: 'left',
        },
      },
      {
        id: 'about-2',
        type: 'text',
        name: 'Текстовый блок',
        settings: {
          title: 'Амурская областная клиническая больница',
          description:
            'Добавьте информацию об истории и деятельности больницы.',
          align: 'left',
        },
      },
    ],
  },
  {
    id: 'contacts',
    title: 'Контакты',
    blocks: [
      {
        id: 'contacts-1',
        type: 'heading',
        name: 'Заголовок',
        settings: {
          text: 'Контакты',
          level: 'h1',
          align: 'left',
        },
      },
      {
        id: 'contacts-2',
        type: 'contacts',
        name: 'Контакты',
        settings: {
          title: 'Контактная информация',
          description:
            'Добавьте адрес, телефоны и график работы больницы.',
        },
      },
    ],
  },
]

// --------------------------------------------------
// Вспомогательные функции
// --------------------------------------------------


export function clonePages(pagesList) {
  return pagesList.map((page) => ({
    ...page,
    blocks: copyBlocks(page.blocks),
  }))
}

// --------------------------------------------------
// Главный баннер: создание и нормализация настроек
// --------------------------------------------------

export function normalizePagesHero(pagesList) {
  return pagesList.map((page) => ({
    ...page,
    blocks: page.blocks.map((block) => {
      if (block.type !== 'hero') {
        return block
      }

      return {
        ...block,
        settings: normalizeHeroSettings(block.settings),
      }
    }),
  }))
}

// --------------------------------------------------
// Настройки блоков по умолчанию
// --------------------------------------------------

export function createBlockSettings(type) {
  const defaults = getBlockContract(type)?.createLegacyDefaults?.() ?? createContractDefaults(type)
  if (defaults) return defaults
  return { title: 'Новый блок', description: '' }
}
