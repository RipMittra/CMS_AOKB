// Archive shell adapted to Nuxt. Missing CMS sections link to the official site.
export const hospital = {
  name: 'Амурская областная клиническая больница',
  address: '675028, г. Благовещенск, ул. Воронкова, 26',
  mapUrl: 'https://yandex.ru/map-widget/v1/?source=constructor&um=constructor%3A392ce31a4a2398cd96dcfd97e08c583aa31a229edf28162a2d55b1c961872f6d',
}
export const contacts = [
  { label: 'Единый колл-центр', phone: '+7 (4162) 222-888', phoneLink: '+74162222888' },
  { label: 'Платные услуги', phone: '+7 (914) 550-03-23', phoneLink: '+79145500323' },
  { label: 'Горячая линия', phone: '+7 (914) 041-50-66', phoneLink: '+79140415066' },
]
export const paidServicesUrl = 'https://aokb28.su/hospital//'
export const sectionOverviewPaths = {
  patients: '/patients/',
  specialists: '/for-specialists/',
  about: '/about/',
}
export const sectionMaterialPaths = {
  consultation: '/patients/demo-2/',
  admission: '/patients/demo-3/',
  guidelines: '/for-specialists/demo-13/',
  history: '/about/demo-16/',
}
export const navigation = [
  { id: 'patients', title: 'Пациентам', to: 'https://aokb28.su/hospital-patient/', groups: [
    { title: 'Приём и лечение', links: [
      { title: 'Как обратиться в консультативную поликлинику', to: sectionMaterialPaths.consultation, publishedOnly: true },
      { title: 'Плановое поступление в стационар', to: sectionMaterialPaths.admission, publishedOnly: true },
      { title: 'Как попасть на приём', to: 'https://aokb28.su/hospital-patient/reception-and-treatment/' },
      { title: 'Госпитализация от А до Я', to: 'https://aokb28.su/hospital-patient/hospitalization/' },
    ] },
    { title: 'Сервисы', links: [
      { title: 'Запись через Регистратуру28', to: 'https://xn--28-6kcanlw5ddbimco.xn--p1ai/' },
      { title: 'Контакты больницы', to: '/contacts' },
    ] },
  ] },
  { id: 'specialists', title: 'Специалистам', to: 'https://aokb28.su/dlya-spetsialistov/', groups: [
    { title: 'Работа и развитие', links: [
      { title: 'Вакансии', to: 'https://aokb28.su/vakansii/' },
      { title: 'Клинические рекомендации', to: 'https://aokb28.su/documents/clinical-guidelines/', localPath: sectionMaterialPaths.guidelines },
      { title: 'Корпоративный портал «Медикс»', to: 'https://korp-portal.amurokb.ru/' },
    ] },
  ] },
  { id: 'about', title: 'О больнице', to: 'https://aokb28.su/about-hospital/', groups: [
    { title: 'Наша больница', links: [
      { title: 'Начало истории областной больницы', to: sectionMaterialPaths.history, publishedOnly: true },
      { title: 'Руководство', to: 'https://aokb28.su/about/managment/' },
      { title: 'Наши специалисты', to: 'https://aokb28.su/specialists/' },
    ] },
    { title: 'Документы', links: [
      { title: 'Документы АОКБ', to: 'https://about/?tab_74-6f-70-69-63-73-2d-61-62-6f-75-74=about-documents/' },
      { title: 'Политика конфиденциальности', to: 'https://aokb28.su/policy/' },
    ] },
  ] },
  { id: 'services', title: 'Услуги', to: '/services' },
  { id: 'centers', title: 'Центры', to: '/centers' },
  { id: 'contacts', title: 'Контакты', to: '/contacts' },
]
