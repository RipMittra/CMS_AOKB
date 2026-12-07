export const newsArchiveUrl = 'https://aokb28.su/news/'

export const defaultNewsItems = [
  { id: '3411', category: 'Объявления', title: 'Внимание! Горячая линия!', image: 'https://www.aokb28.su/upload/iblock/237/5bonlledtxkf1td02o9sxf7gkos6gyxj.png' },
  { id: '3413', category: 'Новости больницы', title: 'Заслуженный работник здравоохранения РФ', image: 'https://www.aokb28.su/upload/iblock/465/ipruofrtlxoyldlfx84l8ycecmrstx7o.jpg' },
  { id: '3412', category: 'Профилактика', title: 'Неделя борьбы с сахарным диабетом', image: 'https://www.aokb28.su/upload/iblock/f2d/lj4tbfmgksio1gk5m19fsy9xnam91keb.jpg' },
  { id: '3409', category: 'Профилактика', title: 'Неделя профилактики рака лёгких' },
  { id: '3386', category: 'Новости больницы', title: 'Врачи АОКБ одними из первых на ДВ занялись ревизионным эндопротезированием' },
  { id: '816', category: 'Новости больницы', title: 'Пациенты областной больницы могут обратиться к главному врачу из палаты' },
].map(item => ({ ...item, linkUrl: `${newsArchiveUrl}${item.id}/` }))
