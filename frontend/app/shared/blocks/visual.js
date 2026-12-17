import { optionalBoundedString } from './validation.js'
import { createId } from './ids.js'
import { validBasicSettings } from './basic.js'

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

export function normalizeHeroSettings(settings = {}) {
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

const heroDefaults = () => ({
  slides: [createDefaultHeroSlide()],
  autoplay: true,
  intervalSeconds: 5,
})

const infoTilesDefaults = () => ({
  searchable: false,
  filterable: false,
  title: 'Полезная информация',
  columns: 3,
  tileSize: 'normal',
  items: [
    { id: createId('tile'), title: 'Запись к врачу', description: 'Информация о записи на приём', actionType: 'none', actionUrl: '', visualType: 'icon', icon: 'calendar', imageUrl: '', imageAlt: '', backgroundColor: '#ffffff', textColor: '#23313e', accentColor: '#17679b' },
    { id: createId('tile'), title: 'Документы', description: 'Памятки и инструкции', actionType: 'none', actionUrl: '', visualType: 'icon', icon: 'document', imageUrl: '', imageAlt: '', backgroundColor: '#ffffff', textColor: '#23313e', accentColor: '#17679b' },
  ],
})

const sliderDefaults = () => ({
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
})


export function validInfoTilesSettings(settings) {
  if (!validBasicSettings(settings)) return false
  if ('displayMode' in settings && !['tiles','list'].includes(settings.displayMode)) return false
  const string = optionalBoundedString
  if(['searchable','filterable'].some(key=>key in settings && typeof settings[key]!=='boolean'))return false
  if('items' in settings && (!Array.isArray(settings.items) || settings.items.length>(settings.displayMode === 'list' ? 2000 : 1000)))return false
  return (settings.items ?? []).every(row=>row && typeof row==='object' && !Array.isArray(row) &&
    string(row,'category',200) && string(row,'actionUrl',2048))
}

const define = (type, title, description, createDefaults, extra = {}) => Object.freeze({
  type, title, description, category: 'content', acceptsChildren: false,
  createDefaults, validateSettings: validBasicSettings, rendererKey: type, editorKey: type, ...extra,
})

export const VISUAL_BLOCK_DEFINITIONS = Object.freeze({
  hero: define('hero', 'Главный баннер', 'Заголовок, описание и кнопка', heroDefaults),
  demoBanner: define('demoBanner', 'Демонстрационный баннер АОКБ', 'Первый экран с изображением, текстом и ссылками', () => ({ title: 'Новый блок', description: '' })),
  slider: define('slider', 'Слайдер', 'Слайдер с кнопками', sliderDefaults),
  infoTiles: define('infoTiles', 'Информационные плитки', 'Редактируемая сетка информационных карточек', infoTilesDefaults, {
    validateSettings: validInfoTilesSettings,
    // The historical createDefinedBlock API is independent of the production defaults.
    defaults: { title: '', description: '', items: [], searchable:false, filterable:false },
    fields: [
      { path: 'title', label: 'Заголовок', control: 'text' },
      { path: 'description', label: 'Описание', control: 'textarea' },
      { path: 'items', label: 'Карточки', control: 'collection' },
    ],
  }),
})
