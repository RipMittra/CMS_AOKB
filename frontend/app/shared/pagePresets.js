// Compositions of existing blocks, not additional permanent block types.
import { createLayout } from './blocks/layouts.js'

import sanitizeHtml from 'sanitize-html'
import { servicePresets } from './servicePresets.js'
import { perinatalCenterBlocks } from './perinatalCenterPreset.js'
const text=(title,description)=>({type:'text',name:title,settings:{title,description}})
const entry=name=>({name,address:'',hours:'',phone:'',email:'',inHeader:false})
const templates={
  editorialArticle:{title:'Компактный информационный материал',description:'Вступление и смысловой текст. Абзацы редактируются внутри одного блока.',blocks:[{type:'section',name:'Информационный материал',settings:{title:'Информационный материал',presentation:'overview'},children:[{type:'text',name:'Вступление',settings:{title:'Название материала',description:'Добавьте краткое вступление.',presentation:'lead'}},{type:'text',name:'Основной текст',settings:{title:'Основные сведения',descriptionHtml:'<p>Добавьте согласованный текст материала.</p><p>Несколько абзацев можно хранить и редактировать в этом же блоке.</p>'}}]}]},
  photoGroup:{title:'Группа фотографий',description:'Явная группа с тремя колонками. Фотографии можно добавлять, удалять и перемещать.',blocks:[{type:'columns3',name:'Фотографии',settings:{title:'Фотографии',presentation:'gallery'},children:[1,2,3].map(i=>({type:'image',name:'Фотография '+i,settings:{src:'',alt:'',caption:'',openOriginal:true}}))}]},
  ...servicePresets,
  centers:{title:'Центры: Перинатальный центр',description:'Официальный пример: описание центра, 13 подразделений, сотрудники, расписание и документы. Содержимое страницы; общий справочник не изменяется. Источники прочитаны 1 декабря 2026.',blocks:[]},
  patients:{title:'Пациентам: навигация раздела',description:'Плитки маршрутов, памятки и контакты.',blocks:[
    text('Пациентам','Укажите, какую помощь и информацию пациент найдёт в этом разделе.'),
    {type:'infoTiles',name:'Маршруты пациента',settings:{title:'Выберите нужную информацию',tileSize:'normal',columns:3,
      items:['Запись на приём','Подготовка к госпитализации','Подготовка к исследованиям','Платные услуги','Документы и правила','Контакты'].map(title=>({title,description:'Добавьте краткое описание и ссылку.',visualType:'none',actionType:'none',actionUrl:''}))}},
    text('Порядок обращения','Добавьте согласованную инструкцию: куда обратиться, какие документы потребуются и как уточнить условия.'),
    text('Документы и правила','Добавьте названия актуальных документов и ссылки на файлы с помощью редактора текста.'),
    {type:'contactDirectory',name:'Контакты для пациентов',settings:{title:'Куда обратиться за уточнением',entries:[entry('Справочная служба')],siteContacts:false,searchable:true}},
  ]},
  patientGuide:{title:'Памятка пациенту',description:'Пошаговая инструкция, подготовка и контакты.',blocks:[
    text('О памятке','Укажите, для какой ситуации подготовлена эта памятка и кем согласована информация.'),
    {type:'list',name:'Порядок действий',settings:{title:'Порядок действий',listType:'number',items:['Укажите первый шаг.','Укажите следующий шаг.','Укажите способ уточнения информации.']}},
    text('Что подготовить','Добавьте согласованный перечень документов и требования подготовки. Не оставляйте шаблонные подсказки при публикации.'),
    {type:'contactDirectory',name:'Контакт для уточнений',settings:{title:'Уточнить информацию',entries:[entry('Ответственное подразделение')],siteContacts:false,searchable:false}},
  ]},
  departments:{title:'Подразделения: обзор',description:'Введение, карточки подразделений и порядок обращения. Требует заполнения.',blocks:[
    {type:'heading',name:'Заголовок раздела',settings:{text:'Подразделения',level:'h1'}},
    text('О разделе','Требует заполнения: добавьте согласованное введение о структуре организации.'),
    {type:'infoTiles',name:'Каталог подразделений',settings:{title:'Подразделения организации',tileSize:'normal',columns:3,searchable:true,filterable:true,items:[{title:'Требует заполнения: официальное название',category:'',description:'Требует заполнения: краткое описание и ссылка на страницу подразделения.',visualType:'none',actionType:'none',actionUrl:''}]}},
    text('Порядок обращения','Требует заполнения: укажите согласованный порядок обращения и источник информации.'),
  ]},
  department:{title:'Страница подразделения',description:'Описание, направления работы, порядок обращения, контакты и документы. Требует заполнения.',blocks:[
    {type:'heading',name:'Название подразделения',settings:{text:'Требует заполнения: официальное название подразделения',level:'h1'}},
    text('О подразделении','Требует заполнения: согласованное описание, источник и дата проверки.'),
    {type:'list',name:'Направления работы',settings:{title:'Направления работы',listType:'bullet',items:['Требует заполнения: добавьте подтверждённые направления работы.']}},
    text('Порядок обращения','Требует заполнения: порядок обращения, необходимые документы и способ уточнения информации.'),
    text('Связанные контакты','Требует заполнения: добавьте ссылки на проверенные записи общего справочника контактов.'),
    text('Дополнительные документы','Требует заполнения: добавьте актуальные документы и ссылки на файлы либо удалите этот блок.'),
  ]},
  contacts:{title:'Контакты организации',description:'Основные способы связи, справочник, адреса, графики и проезд. Требует заполнения.',blocks:[
    {type:'heading',name:'Заголовок раздела',settings:{text:'Контакты',level:'h1'}},
    {type:'contactDirectory',name:'Основные контакты',settings:{title:'Основные контакты',address:'',hours:'',entries:[entry('')],siteContacts:false,searchable:false}},
    {type:'tabs',name:'Разделы контактов',settings:{},children:[
      {type:'section',name:'Контакты подразделений',settings:{title:'Контакты подразделений'},children:[
        {type:'contactDirectory',name:'Справочник подразделений',settings:{title:'',entries:[entry('')],siteContacts:false,searchable:true}},
      ]},
      {type:'section',name:'Как добраться',settings:{title:'Как добраться'},children:[
        text('Инструкция проезда','Требует заполнения: укажите проверенный адрес, вход, транспорт, источник и дату проверки.'),
        {type:'contactMap',name:'Карта проезда',settings:{title:'Место посещения',address:'',mapUrl:'',routeUrl:''}},
      ]},
      {type:'section',name:'Платные услуги',settings:{title:'Платные услуги'},children:[
        {type:'contactDirectory',name:'Контакты платных услуг',settings:{title:'',entries:[entry('')],siteContacts:false,searchable:false}},
      ]},
      {type:'section',name:'Реквизиты',settings:{title:'Реквизиты'},children:[
        text('Реквизиты организации','Требует заполнения: добавьте согласованные реквизиты и источник информации.'),
      ]},
    ]},
  ]},
}
export function getPagePresets(){return ['editorialArticle','photoGroup','centers','departments','department','contacts',...Object.keys(servicePresets)].map(id=>({id,title:templates[id].title,description:templates[id].description,kind:["editorialArticle","photoGroup"].includes(id)?"fragment":"page"}))}
export function hasVisibleH1(items){
  const richH1 = value => typeof value==='string' && /<h1(?:\s|>)/i.test(sanitizeHtml(value,{allowedTags:['h1'],allowedAttributes:{}}))
  return items.some(block=>{
    if(block.hidden)return false
    const data=block.settings ?? block.data ?? {}
    if(block.type==='heading' && data.level==='h1')return true
    if(block.type==='demoBanner')return true
    if(['text','contacts','departments','news'].includes(block.type) && richH1(data.descriptionHtml))return true
    if(block.type==='news' && Array.isArray(data.items) && data.items.some(item=>richH1(item.descriptionHtml)))return true
    // Any titled slide can become visible after navigation/autoplay.
    if(block.type==='hero' && (Array.isArray(data.slides) ? data.slides.some(slide=>slide.title || richH1(slide.descriptionHtml)) : data.title || richH1(data.descriptionHtml)))return true
    return hasVisibleH1(block.children ?? [])
  })
}
export function createPresetBlocks(id,createId=()=>crypto.randomUUID(),existingBlocks=[]){
  if (id === 'centersDirectory') {
    const catalog = createLayout('catalog', createId())
    catalog.name = 'Центры и отделения'
    Object.assign(catalog.settings, {title:'Центры',collectionLabel:'Отделения',preset:'centers'})
    return [{id:createId(),type:'heading',name:'Заголовок раздела',settings:{text:'Центры',level:hasVisibleH1(existingBlocks) ? 'h2' : 'h1'}}, catalog]
  }
  if(!Object.hasOwn(templates,id))throw new Error('Неизвестный набор блоков')
  if (id === 'centers') {
    const blocks = structuredClone(perinatalCenterBlocks)
    function identify(block) {
      block.id = createId()
      if (block.type === 'employees') for (const employee of block.settings.items) employee.id = createId()
      for (const child of block.children ?? []) identify(child)
    }
    for (const block of blocks) {
      identify(block)
      if (block.type === 'heading' && block.settings.level === 'h1' && hasVisibleH1(existingBlocks)) block.settings.level = 'h2'
    }
    return blocks
  }
  const blocks=structuredClone(templates[id].blocks)
  if(hasVisibleH1(existingBlocks))for(const block of blocks)if(block.type==='heading' && block.settings.level==='h1')block.settings.level='h2'
  function identify(block){
    block.id=createId()
    if(block.type==='infoTiles')for(const item of block.settings.items)item.id=createId()
    if(block.type==='contactDirectory')for(const entry of block.settings.entries)entry.id=createId()
    for(const child of block.children ?? [])identify(child)
  }
  for(const block of blocks)identify(block)
  return blocks
}
