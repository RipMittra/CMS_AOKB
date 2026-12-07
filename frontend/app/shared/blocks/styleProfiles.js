import { LAYOUTS } from './layouts.js'

const pilotProfiles = Object.freeze({
  text: {
    typography: 'Текст блока',
    color: 'Цвет текста',
    fontSize: 'Размер основного текста, px',
    align: 'Выравнивание текста',
    hint: 'Размер заголовка задан шаблоном. Выравнивание отдельных абзацев можно изменить в редакторе текста.',
  },
  image: {
    typography: 'Изображение и подпись',
    color: 'Цвет подписи',
    fontSize: 'Размер подписи, px',
    align: 'Положение изображения и подписи',
    alignDefault: 'center',
    fontSizeDefault: 14,
    noJustify: true,
  },
  container: { typography: false, grid: true },
  infoTiles: {
    typography: 'Текст секции и плиток',
    color: 'Цвет заголовка и описания секции',
    fontSize: 'Базовый размер текста, px',
    align: 'Выравнивание текста',
    hint: 'Размер заголовков карточек зависит от размера плиток. Цвет каждой карточки задаётся отдельно ниже.',
  },
})

const defaultProfile = {
  typography: 'Типографика блока',
  color: 'Цвет всего блока',
  fontSize: 'Размер шрифта, px',
  align: 'Выравнивание блока',
}

export function blockStyleProfile(type) {
  return Object.hasOwn(pilotProfiles, type)
    ? pilotProfiles[type]
    : { ...defaultProfile, grid: Object.hasOwn(LAYOUTS, type) && type !== 'tabs' }
}
