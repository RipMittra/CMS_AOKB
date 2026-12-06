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

export function createId(prefix = 'id') {
  const randomId =
    typeof crypto !== 'undefined' &&
    typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`

  return `${prefix}-${randomId}`
}

export function clonePages(pagesList) {
  return pagesList.map((page) => ({
    ...page,
    blocks: copyBlocks(page.blocks),
  }))
}

// --------------------------------------------------
// Главный баннер: создание и нормализация настроек
// --------------------------------------------------

function createDefaultHeroSlide() {
  return {
    id: createId('hero-slide'),
    title: 'Амурская областная клиническая больница',
    description:
      'Информация для пациентов, сведения о медицинских подразделениях и специалистах больницы.',
    mediaUrl: '',
    mediaType: 'image',
    showButton: true,
    buttonText: 'Подробнее',
    buttonUrl: '',
  }
}

function normalizeHeroSettings(settings = {}) {
  const source =
    settings &&
    typeof settings === 'object' &&
    !Array.isArray(settings)
      ? settings
      : {}

  const defaults = {
    autoplay: true,
    intervalSeconds: 5,
  }

  if (Array.isArray(source.slides)) {
    return {
      ...defaults,
      ...source,
      autoplay: source.autoplay ?? defaults.autoplay,
      intervalSeconds:
        Number(source.intervalSeconds) > 0
          ? Number(source.intervalSeconds)
          : defaults.intervalSeconds,

      slides: source.slides.map((slide) => {
        const item =
          slide &&
          typeof slide === 'object' &&
          !Array.isArray(slide)
            ? slide
            : {}

        return {
          id: item.id || createId('hero-slide'),
          title: item.title ?? '',
          description: item.description ?? '',
          ...(typeof item.descriptionHtml === 'string' ? { descriptionHtml: item.descriptionHtml } : {}),
          mediaUrl: item.mediaUrl ?? '',
          mediaType: item.mediaType ?? 'image',
          showButton: item.showButton ?? true,
          buttonText: item.buttonText ?? 'Подробнее',
          buttonUrl: item.buttonUrl ?? '',
        }
      }),
    }
  }

  // Поддержка старого формата title/description.
  return {
    ...defaults,
    autoplay: source.autoplay ?? defaults.autoplay,
    intervalSeconds:
      Number(source.intervalSeconds) > 0
        ? Number(source.intervalSeconds)
        : defaults.intervalSeconds,

    slides: [
      {
        id: createId('hero-slide'),
        title:
          source.title ??
          'Амурская областная клиническая больница',
        description: source.description ?? '',
        ...(typeof source.descriptionHtml === 'string' ? { descriptionHtml: source.descriptionHtml } : {}),
        mediaUrl: source.mediaUrl ?? '',
        mediaType: source.mediaType ?? 'image',
        showButton: source.showButton ?? true,
        buttonText: source.buttonText ?? 'Подробнее',
        buttonUrl: source.buttonUrl ?? '',
      },
    ],
  }
}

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
  switch (type) {
    case 'hero':
      return {
        slides: [createDefaultHeroSlide()],
        autoplay: true,
        intervalSeconds: 5,
      }

    case 'infoTiles':
      return {
        searchable: false,
        filterable: false,
        title: 'Полезная информация',
        columns: 3,
        tileSize: 'normal',
        items: [
          { id: createId('tile'), title: 'Запись к врачу', description: 'Информация о записи на приём', actionType: 'none', actionUrl: '', visualType: 'icon', icon: 'calendar', imageUrl: '', imageAlt: '', backgroundColor: '#ffffff', textColor: '#23313e', accentColor: '#17679b' },
          { id: createId('tile'), title: 'Документы', description: 'Памятки и инструкции', actionType: 'none', actionUrl: '', visualType: 'icon', icon: 'document', imageUrl: '', imageAlt: '', backgroundColor: '#ffffff', textColor: '#23313e', accentColor: '#17679b' },
        ],
      }

    case 'heading':
      return {
        text: 'Новый заголовок',
        level: 'h2',
        align: 'left',
      }

    case 'text':
      return {
        title: 'Текстовый блок',
        description: 'Введите текст для этого блока.',
        align: 'left',
      }

    case 'image':
      return {
        src: '',
        alt: '',
        caption: '',
        align: 'center',
      }

    case 'list':
      return {
        title: 'Новый список',
        items: ['Первый пункт', 'Второй пункт'],
        listType: 'bullet',
      }

    case 'slider':
      return {
        slides: [
          {
            id: createId('slide'),
            title: 'Добро пожаловать',
            text: 'Амурская областная клиническая больница',
            image: '',
          },
          {
            id: createId('slide'),
            title: 'Забота о здоровье',
            text: 'Современная медицинская помощь для пациентов',
            image: '',
          },
          {
            id: createId('slide'),
            title: 'Наши специалисты',
            text: 'Профессионализм и внимание к каждому пациенту',
            image: '',
          },
        ],
      }

    case 'employees':
      return { title:'Сотрудники', description:'', items:[] }

    case 'organizations':
      return {
        title: 'Карусель организаций',
        description: 'Список организаций',
        items: [
          {
            id: 'organization-1',
            name: 'Министерство здравоохранения',
            logo: '',
            url: '',
          },
          {
            id: 'organization-2',
            name: 'Портал государственных услуг',
            logo: '',
            url: '',
          },
          {
            id: 'organization-3',
            name: 'Территориальный фонд ОМС',
            logo: '',
            url: '',
          },
        ],
        itemsPerView: 4,
      }

    case 'infpanel':
      return {
        title: 'Информация для пациентов',
        registryUrl: '',
        gosuslugiUrl: '',
        phone: '+7 (4162) 222-888',
        appealImage: '',
        appealUrl: '',
        honorTitle: 'Доска почёта',
        honorDescription: 'Наши специалисты и их достижения',
        allSpecialistsUrl: '',
        intervalSeconds: 5,
        categories: [
          {
            id: createId('honor-category'),
            name: 'Заслуженные врачи РФ',
            employees: [],
          },
          {
            id: createId('honor-category'),
            name: 'Заслуженные врачи АО',
            employees: [],
          },
        ],
      }

    case 'statistic':
      return {
        title: 'Статистика достижений',
        items: [
          {
            id: createId('stat'),
            label: 'Пациенты',
            value: 703973,
            icon: 'patients',
          },
          {
            id: createId('stat'),
            label: 'Операции',
            value: 381603,
            icon: 'operations',
          },
          {
            id: createId('stat'),
            label: 'Сотрудники',
            value: 2094,
            icon: 'employees',
          },
          {
            id: createId('stat'),
            label: 'Больничные койки',
            value: 850,
            icon: 'beds',
          },
        ],
      }

    case 'awards':
      return {
        title: 'Наши награды',
        description: 'Награды, дипломы и сертификаты больницы',
        awards: [],
      }

    default:
      return {
        title:
          type === 'services'
            ? 'Полезные разделы'
            : type === 'news'
              ? 'Новости'
              : type === 'departments'
                ? 'Отделения'
                : type === 'contacts'
                  ? 'Контактная информация'
                  : 'Новый блок',
        description: '',
      }
  }
}
