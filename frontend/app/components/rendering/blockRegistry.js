import { getCoreMetadata } from '../../shared/blocks/catalog.js'
import { LAYOUTS } from '../../shared/blocks/layouts.js'
import Documents from '../Blocks/documents/Documents.vue'
import Table from '../Blocks/basic/table/Table.vue'
// Единая регистрация типов блоков. Идентификаторы должны оставаться стабильными:
// они уже используются в сохранённых страницах Django.
import InfoTiles from '../Blocks/visual/info-tiles/InfoTiles.vue'
import Awards from '../Blocks/standalone/awards/Awards.vue'
import Contacts from '../Blocks/domain/contacts/Contacts.vue'
import ContentSlider from '../Blocks/visual/slider/ContentSlider.vue'
import Departments from '../Blocks/domain/departments/Departments.vue'
import Employees from '../Blocks/employees/Employees.vue'
import Heading from '../Blocks/basic/heading/Heading.vue'
import HeroBanner from '../Blocks/visual/hero/HeroBanner.vue'
import HomeDemoBanner from '../Blocks/visual/demo-banner/HomeDemoBanner.vue'
import Image from '../Blocks/basic/image/Image.vue'
import InfPanel from '../Blocks/standalone/infpanel/InfPanel.vue'
import List from '../Blocks/basic/list/List.vue'
import News from '../Blocks/domain/news/News.vue'
import Organizations from '../Blocks/standalone/organizations/Organizations.vue'
import Services from '../Blocks/domain/services/Services.vue'
import Statistic from '../Blocks/statistics/Statistic.vue'
import Text from '../Blocks/basic/text/TextBlock.vue'
import Button from '../Blocks/basic/button/Button.vue'
import Divider from '../Blocks/basic/divider/Divider.vue'
import ContactDirectory from '../Blocks/domain/contacts/ContactDirectory.vue'
import ContactMap from '../Blocks/domain/contacts/ContactMap.vue'
import ServiceCatalog from '../Blocks/domain/service-catalog/ServiceCatalog.vue'

const withSettings = (block) => ({ settings: block.settings ?? {} })

export const blockRegistry = {
  documents: {title:'Документы',description:'Список PDF-файлов',component:Documents},
  serviceCatalog:{title:'Каталог услуг из справочника',description:'Поиск и направления опубликованных услуг',component:ServiceCatalog,getProps:block=>({...withSettings(block),blockId:block.id})},
  demoBanner: { title: 'Демонстрационный баннер АОКБ', description: 'Готовый первый экран с записью на приём и фотокомпозицией', component: HomeDemoBanner, getProps: () => ({}) },
  contactDirectory: { title: 'Справочник контактов', description: 'Адреса, графики и телефоны', component: ContactDirectory, getProps: block => ({...withSettings(block), blockId:block.id}) },
  contactMap: { title: 'Карта проезда', description: 'Встраиваемая карта и ссылка на маршрут', component: ContactMap },
  table:{ title:'Таблица',description:'Строки, столбцы и заголовки',component:Table },
  button: { title:'Кнопка / ссылка', description:'Переход на страницу или контакт', component:Button },
  divider: { title:'Разделитель', description:'Горизонтальная линия', component:Divider },
  hero: {
    title: 'Главный баннер',
    description: 'Заголовок, описание и кнопка', component: HeroBanner },
  infoTiles: { title: 'Информационные плитки', description: 'Редактируемая сетка информационных карточек', component: InfoTiles },
  services: {
    title: 'Полезные разделы',
    description: 'Карточки с быстрыми ссылками', component: Services },
  employees: {
    title: 'Сотрудники',
    description: 'Карточки врачей и медицинских специалистов', component: Employees },
  news: {
    title: 'Новости',
    description: 'Блок новостей и объявлений', component: News },
  departments: {
    title: 'Отделения',
    description: 'Блок медицинских подразделений', component: Departments },
  contacts: {
    title: 'Контакты',
    description: 'Адрес и контактная информация', component: Contacts },
  heading: {
    title: 'Заголовок',
    description: 'Заголовок страницы или раздела', component: Heading },
  text: {
    title: 'Текстовый блок',
    description: 'Заголовок и текст', component: Text },
  image: {
    title: 'Изображение',
    description: 'Изображение с подписью', component: Image },
  list: {
    title: 'Список',
    description: 'Маркированный и нумерованный список', component: List },
  slider: {
    title: 'Слайдер',
    description: 'Слайдер с кнопками', component: ContentSlider, getProps: (block) => ({ slides: block.settings?.slides ?? [] }) },
  organizations: {
    title: 'Карусель-организаций',
    description: 'Слайдер с организациями',
    component: Organizations,
    getProps: (block) => ({
      title: block.settings?.title,
      description: block.settings?.description,
      items: block.settings?.items ?? [],
      itemsPerView: block.settings?.itemsPerView ?? 4,
    }),
  },
  infpanel: {
    title: 'Правовая информационная панель',
    description: 'Панель с блоками быстрого взаимодействия', component: InfPanel },
  statistic: {
    title: 'Блок статистики',
    description: 'Счётчики достижений', component: Statistic },
  awards: {
    title: 'Блок наград организации',
    description: 'Дипломы, сертификации и т.д.', component: Awards },
}

export function getBlockDefinition(type) {
  const legacy = blockRegistry[type]
  if (!legacy) return null
  const core = getCoreMetadata(type)
  return core ? { ...legacy, ...core } : legacy
}

// Layout-only block: handled by RecursiveBlockNode, not a Vue leaf component.
export function getBlockMetadata(type) {
  if (LAYOUTS[type] && type !== 'container') return { ...LAYOUTS[type], category:'layout', acceptsChildren:true }
  if (type === 'container') return getCoreMetadata(type)
  return getBlockDefinition(type)
}

export function getBlockProps(block) {
  const definition = getBlockDefinition(block.type)
  return definition?.getProps?.(block) ?? withSettings(block)
}

// Порядок сохранён таким же, как в палитре до рефакторинга.
const paletteOrder = [
  'catalog', 'catalogEntry', 'catalogDetail', 'table', 'section', 'columns2', 'columns3', 'textImage', 'cardGroup', 'card', 'tabs',
  'serviceCatalog', 'button', 'divider', 'documents',
  'container',
  'text', 'heading', 'image', 'list', 'infoTiles', 'hero', 'demoBanner', 'services', 'news',
  'departments', 'contacts', 'contactDirectory', 'contactMap', 'slider', 'employees', 'organizations',
  'infpanel', 'statistic', 'awards',
]

const paletteDescriptions = {
  catalog: 'Каталог с боковым меню и списком разделов.',
  catalogEntry: 'Отдельная запись каталога, например центр.',
  catalogDetail: 'Подраздел внутри записи, например отделение.',
  section: 'Группа блоков, расположенных в одной колонке.',
  columns2: 'Область страницы с двумя колонками.',
  columns3: 'Область страницы с тремя колонками.',
  textImage: 'Сочетание текстового блока и изображения.',
  cardGroup: 'Сетка карточек с одинаковой структурой.',
  card: 'Карточка для заголовка, текста, изображения и ссылки.',
  tabs: 'Переключаемые вкладки с отдельным содержимым.',
  container: 'Контейнер для размещения нескольких блоков.',
}

export function getAvailableBlocks(includeRecords = false) {
  return paletteOrder
    .map((type) => {
      if (!includeRecords && ['catalogEntry','catalogDetail'].includes(type)) return null
      const definition = getBlockMetadata(type)
      if (!definition || definition.availableInPalette === false) return null
      return { type, title: definition.title, description: definition.description ?? paletteDescriptions[type] ?? 'Содержательный блок для страницы.' }
    })
    .filter(Boolean)
}
