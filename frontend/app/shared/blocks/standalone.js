import { validBasicSettings } from './basic.js'
import { createId } from './ids.js'

const define = (type, title, description, createDefaults) => Object.freeze({
  type, title, description, category: 'content', acceptsChildren: false,
  createDefaults, validateSettings: validBasicSettings, rendererKey: type, editorKey: type,
})

export const STANDALONE_BLOCK_DEFINITIONS = Object.freeze({
  organizations: define('organizations', 'Карусель-организаций', 'Слайдер с организациями', () => ({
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
  })),
  infpanel: define('infpanel', 'Правовая информационная панель', 'Панель с блоками быстрого взаимодействия', () => ({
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
  })),
  statistic: define('statistic', 'Блок статистики', 'Счётчики достижений', () => ({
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
  })),
  awards: define('awards', 'Блок наград организации', 'Дипломы, сертификации и т.д.', () => ({
    title: 'Наши награды',
    description: 'Награды, дипломы и сертификаты больницы',
    awards: [],
  })),
})
