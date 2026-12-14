export const BASIC_TYPES = ['heading','text','image','list','button','divider','table','documents']
export const LAYOUTS = {
 catalog:{ title:'Каталог с боковым меню', columns:1 },
 catalogEntry:{ title:'Запись каталога / центр', columns:1 },
 catalogDetail:{ title:'Вложенная запись / отделение', columns:1 },
 container:{ title:'Контейнер', columns:2 }, section:{ title:'Секция', columns:1 },
 columns2:{ title:'Две колонки', columns:2 }, columns3:{ title:'Три колонки', columns:3 },
 textImage:{ title:'Текст + изображение', columns:2 }, cardGroup:{ title:'Группа карточек', columns:3 }, card:{ title:'Карточка', columns:1 },
 tabs: { title: 'Вкладки', columns: 1 },
}
export function allowedChildren(type) {
 if (type === 'catalog') return ['catalogEntry']
 if (type === 'catalogEntry') return [...BASIC_TYPES,'employees','contactDirectory','contactMap','section','catalogDetail']
 if (type === 'catalogDetail') return [...BASIC_TYPES,'employees','contactDirectory','contactMap','section','textImage']
 if (type === 'tabs') return ['section']
 if (type === 'section') return [...BASIC_TYPES,'employees','contactDirectory','contactMap',...Object.keys(LAYOUTS).filter(t => !['card','catalogEntry','catalogDetail'].includes(t))]
 if (type === 'cardGroup') return ['card']
 if (type === 'card') return ['image','heading','text','button']
 if (type === 'textImage') return ['text','image']
 if (['columns2','columns3'].includes(type)) return BASIC_TYPES
 return LAYOUTS[type] ? [...BASIC_TYPES, 'employees', 'contactDirectory', 'contactMap', ...Object.keys(LAYOUTS).filter(t => !['card','tabs','catalogEntry','catalogDetail'].includes(t))] : []
}
export function createLayout(type,id) {
 const layout = LAYOUTS[type]
 const block = { id,type,name:layout.title,schemaVersion:1,settings:{ layout:{ columns:layout.columns,gap:24 } },children:[] }
 if (type === 'catalog') block.settings = { title:'Каталог', descriptionLabel:'Описание', collectionLabel:'Записи', searchable:true, source:'inline', formatVersion:1 }
 if (type === 'catalogEntry') block.settings = { title:'Новая запись' }
 if (type === 'catalogDetail') block.settings = { title:'Новая вложенная запись' }
 if (type === 'card') Object.assign(block.settings,{ backgroundColor:'#F4F5F7',borderRadius:12,padding:20 })
 if (type === 'textImage') block.children = [
  { id:`${id}-text`,type:'text',name:'Текст',settings:{ description:'Введите текст секции' } },
  { id:`${id}-image`,type:'image',name:'Изображение',settings:{ src:'',alt:'' } },
 ]
 return block
}
export function validTable(settings) {
 const rows = settings?.rows
 return Array.isArray(rows) && rows.length >= 1 && rows.length <= 50 && Array.isArray(rows[0]) && rows[0].length >= 1 && rows[0].length <= 12 && rows.every(row => Array.isArray(row) && row.length === rows[0].length && row.every(cell => typeof cell === 'string' && cell.length <= 10000))
}
