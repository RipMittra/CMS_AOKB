// Ordinary page content; directories remain optional.
const heading = text => ({type:'heading',name:text,settings:{text,level:'h1'}})
const docs = title => ({type:'documents',name:title,settings:{title,items:[]}})
export const servicePresets = {
  servicesOverview:{title:'Услуги и подразделения',description:'Два входа: список услуг и структура подразделений. Заполните подтверждёнными материалами.',blocks:[
    heading('Услуги'),
    {type:'tabs',name:'Услуги и подразделения',settings:{},children:[
      {id:'services-list-section',type:'section',name:'Услуги',settings:{title:'Услуги'},children:[{id:'services-inline-list',type:'infoTiles',name:'Список услуг',settings:{title:'',displayMode:'list',searchable:true,filterable:true,items:[]}}]},
      {id:'services-units-section',type:'section',name:'Подразделения',settings:{title:'Подразделения'},children:[{id:'services-unit-catalog',type:'catalog',name:'Подразделения',settings:{title:'Подразделения',preset:'departments',source:'inline',formatVersion:1,searchable:true,descriptionLabel:'Информация',collectionLabel:'Отделения'},children:[]}]},
    ]},
    {type:'button',name:'Платные услуги',settings:{text:'Платные услуги',url:'https://aokb28.su/hospital/price-list/index.php?ID=3098'}},
  ]},
  servicePage:{title:'Информация об услуге',description:'Добавьте только подтверждённые сведения о получении услуги, контакты и документы.',blocks:[]},
  paidServices:{title:'Платные услуги',description:'Подтверждённый порядок обращения и официальный прейскурант.',blocks:[heading('Платные услуги'),docs('Прейскурант'),docs('Документы и правила')]},
}
