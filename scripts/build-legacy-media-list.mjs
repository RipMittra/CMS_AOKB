import fs from 'node:fs/promises';
const root = new URL('../../', import.meta.url);
const audit = JSON.parse(await fs.readFile(new URL('WebProject_V1/отчёты/AOKB_MEDIA_AUDIT.json', root)));
const local = JSON.parse(await fs.readFile(new URL('media/inventory.json', root)));
const esc = value => `"${String(value ?? '').replaceAll('"', '""')}"`;
const section = page => {
  const p = new URL(page).pathname;
  if (p.startsWith('/hospital-patient/')) return 'Пациентам /patients/ — соответствующая тема и запись';
  if (p.startsWith('/dlya-spetsialistov/') || p.startsWith('/specialists/') || p.startsWith('/info-letters/') || p.startsWith('/vakansii/')) return 'Специалистам /for-specialists/ — соответствующая тема';
  if (p.startsWith('/hospital/centers/')) return 'Центры /centers/ — запись центра или отделения';
  if (p.startsWith('/hospital/') || p.startsWith('/services/')) return 'Услуги /services/ — соответствующая запись inline-каталога';
  if (p.startsWith('/documents/')) return 'О больнице /about/ — раздел документов или соответствующая тема';
  if (p.startsWith('/news/')) return 'Новости — запись новости';
  if (p.startsWith('/contacts/')) return 'Контакты /contacts/ — содержимое страницы';
  return 'Определить по странице-источнику';
};
const rows = audit.assets;
const imageTypes = new Set(['png','jpg','jpeg','gif','webp','svg','bmp','tif','tiff','avif','ico']);
const videoTypes = new Set(['mp4','webm','mov','avi']);
const category = (a) => {
  const type = new URL(a.url).pathname.split('.').pop().toLowerCase();
  if (videoTypes.has(type)) return 'Видео';
  if (!imageTypes.has(type)) return 'Документ';
  if (a.pages.some(p => /\/about\/(?:specialists|managment)|\/specialists\//i.test(new URL(p).pathname))) return 'Возможное фото сотрудника';
  return 'Изображение';
};
const confidence = a => {
  const p = new URL(a.url).pathname;
  if (p.startsWith('/upload/')) return p.startsWith('/upload/resize_cache/') ? 'Размерная копия; найти оригинал' : 'Основной файл';
  if (p.startsWith('/local/templates/')) return 'Графика шаблона';
  if (p.includes('/assets/image/')) return 'Относительный адрес шаблона; проверить существование';
  return 'Вне /upload/; проверить существование';
};
const header = ['Категория','URL файла','Тип','Страницы-источники','Куда в CMS','Признак','Локальный файл','Статус сопоставления'];
const lines = [header.map(esc).join(';')];
for (const a of rows) {
  const path = new URL(a.url).pathname;
  const type = path.split('.').pop().toLowerCase();
  const sameName = local.filter(x => x.path.replaceAll('\\','/').split('/').pop().toLowerCase() === path.split('/').pop().toLowerCase());
  lines.push([category(a),a.url,type,a.pages.join(' | '),[...new Set(a.pages.map(section))].join(' | '),confidence(a),sameName.map(x=>x.path).join(' | '),sameName.length ? 'Совпадение имени; проверить содержимое' : 'Наличие локальной копии не подтверждено'].map(esc).join(';'));
}
await fs.writeFile(new URL('WebProject_V1/отчёты/AOKB_MEDIA_TRANSFER_LIST.csv', root), '\ufeff'+lines.join('\r\n'));
const localLines = [['Локальный URL','Тип','Путь','SHA256','Связь со старым сайтом'].map(esc).join(';'),...local.map(x => [x.url,x.category,x.path,x.sha256,'Не подтверждена без исходного URL или сравнения содержимого'].map(esc).join(';'))];
await fs.writeFile(new URL('WebProject_V1/отчёты/AOKB_LOCAL_MEDIA.csv', root), '\ufeff'+localLines.join('\r\n'));
console.log(JSON.stringify({sourceFiles:rows.length, localFiles:local.length, failedPages:audit.failures.length}));
