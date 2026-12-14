// Independent expected outcomes for shared JS/Python checks. No generated snapshots of
// the current validators: every boundary and error is specified here explicitly.
const uuid = 'b95f78e8-fb47-4a56-bc72-4fdb2d45c511'
const maxRevision = Number.MAX_SAFE_INTEGER
const contact = {name:'Имя',address:'Адрес',hours:'График',phone:'Телефон'}
const map = {title:'Карта',address:'Адрес',mapUrl:'',routeUrl:''}
const link = {directoryId:uuid,directoryRevision:1}
const text = (length, glyph='😀') => glyph.repeat(length)

function block(version, type, settings, id, children) {
  const b = version === 1 ? {id,type,settings} : {id,type,data:settings,style:{},responsive:{}}
  if (children) b.children = children
  return b
}

export function validationParityCases() {
  const cases = []
  function add(name, type, settings, accepted) {
    for (const version of [1,2]) {
      const target = block(version,type,settings,'target')
      const blocks = type === 'catalogEntry' ? [block(version,'catalog',{},'root',[target])]
        : type === 'catalogDetail' ? [block(version,'catalog',{},'root',[block(version,'catalogEntry',{},'entry',[target])])]
        : [target]
      cases.push({name:`${name}:v${version}`, document:{schemaVersion:version,blocks}, accepted})
    }
  }
  function limit(name, type, max, settings) {
    // BMP, astral, and mixed Unicode strings. A code point is not a grapheme.
    for (const [label, value, accepted] of [
      ['bmp-max',text(max,'Я'),true], ['bmp-over',text(max+1,'Я'),false],
      ['emoji-max',text(max),true], ['emoji-over',text(max+1),false],
      ['mixed-max','Я'+text(max-1),true], ['mixed-over','Я'+text(max),false],
    ]) add(`${name}:${label}`,type,settings(value),accepted)
  }
  limit('heading-text','heading',1000,value=>({text:value}))
  limit('table-cell','table',10000,value=>({rows:[[value]]}))
  limit('documents-title','documents',300,value=>({title:value}))
  limit('document-item-title','documents',300,value=>({items:[{title:value,url:'/a.pdf'}]}))
  limit('document-item-url','documents',2048,value=>({items:[{title:'A',url:value}]}))
  limit('service-title','serviceCatalog',300,value=>({title:value}))
  for (const [key,max] of Object.entries({id:100,name:300,position:500,department:500,experience:100,description:10000,imageUrl:2048,linkUrl:2048,biographyHtml:100000,sourceUrl:2048}))
    limit(`employee-${key}`,'employees',max,value=>({items:[{[key]:value}]}))
  for (const [key,max] of Object.entries({category:200,actionUrl:2048}))
    limit(`tile-${key}`,'infoTiles',max,value=>({items:[{[key]:value}]}))
  for (const [key,max] of Object.entries({name:500,address:500,hours:500,phone:500,email:254,group:200,purpose:500,linkText:200,linkUrl:2048}))
    limit(`contact-${key}`,'contactDirectory',max,value=>({entries:[{...contact,[key]:value}]}))
  limit('contact-method-phone','contactDirectory',500,value=>({entries:[{...contact,methods:[{kind:'phone',label:'',value}]}]}))
  limit('contact-method-email','contactDirectory',254,value=>({entries:[{...contact,methods:[{kind:'email',label:'',value}]}]}))
  limit('contact-method-label','contactDirectory',200,label=>({entries:[{...contact,methods:[{kind:'phone',label,value:''}]}]}))
  for (const key of Object.keys(map)) limit(`map-${key}`,'contactMap',2048,value=>({...map,[key]:value}))
  for (const type of ['catalog','catalogEntry','catalogDetail'])
    for (const key of ['title','descriptionLabel','collectionLabel']) limit(`${type}-${key}`,type,300,value=>({[key]:value}))
  for (const type of ['catalogEntry','catalogDetail']) {
    limit(`${type}-summary`,type,1000,value=>({unitSummary:value}))
    limit(`${type}-hours`,type,500,value=>({unitHours:value}))
    for (const field of ['directoryRevision','directoryPublishedRevision']) {
      for (const [suffix,value,accepted] of [
        ['minimum',1,true],['maximum',maxRevision,true],['overflow',maxRevision+1,false],
        ['zero',0,false],['negative',-1,false],['fraction',1.5,false],['boolean',true,false],['null',null,false],['string','1',false],
      ]) add(`${type}-${field}-${suffix}`,type,{...link,[field]:value},accepted)
    }
    add(`${type}-published-without-binding`,type,{directoryPublishedRevision:1},false)
  }
  for (const [name,settings,accepted] of [
    ['missing-items',{},true],['empty-items',{items:[]},true],['null-items',{items:null},false],
    ['extra-item-key',{items:[{title:'A',url:'/a.pdf',extra:1}]},false],
    ['missing-title',{items:[{url:'/a.pdf'}]},false],['missing-url',{items:[{title:'A'}]},false],
    ['null-item',{items:[null]},false],['array-item',{items:[[]]},false],
    ['valid-item',{items:[{title:'A',url:'/a.pdf'}]},true],
    ['max-items',{items:Array.from({length:100},()=>({title:'A',url:'/a.pdf'}))},true],
    ['too-many-items',{items:Array.from({length:101},()=>({title:'A',url:'/a.pdf'}))},false],
  ]) add(`documents-${name}`,'documents',settings,accepted)
  for (const [name,settings,accepted] of [
    ['missing-mode',{},true],['null-mode',{displayMode:null},false],['unknown-mode',{displayMode:'x'},false],
    ['profile-single',{displayMode:'profile',items:[{}]},true],['profile-empty',{displayMode:'profile',items:[]},false],
  ]) add(`employees-${name}`,'employees',settings,accepted)
  for (const [name,settings,accepted] of [
    ['valid',{entries:[contact],siteContacts:true,searchable:false},true],['no-entries',{},false],
    ['null-entries',{entries:null},false],['invalid-row',{entries:[false]},false],
    ['missing-required',{entries:[{name:'Имя'}]},false],['bad-header',{entries:[{...contact,inHeader:1}]},false],
    ['bad-site-flag',{entries:[],siteContacts:'false'},false],['bad-search-flag',{entries:[],searchable:1},false],
    ['max-entries',{entries:Array.from({length:100},()=>({...contact}))},true],
    ['over-entries',{entries:Array.from({length:101},()=>({...contact}))},false],
    ['duplicate-ids',{entries:[{...contact,id:'x'},{...contact,id:'x'}]},false],
  ]) add(`contact-directory-${name}`,'contactDirectory',settings,accepted)
  for (const [name,settings,accepted] of [
    ['default',{},true], ['local',{contactMode:'local'},true], ['selected',{contactMode:'selected',sourceBlockId:'main',selectedContactIds:['b','a']},true],
    ['invalid-mode',{contactMode:'x'},false], ['null-mode',{contactMode:null},false], ['object-mode',{contactMode:{}},false],
    ['null-ids',{selectedContactIds:null},false], ['string-ids',{selectedContactIds:'a'},false], ['duplicate-ids',{selectedContactIds:['a','a']},false],
    ['empty-id',{selectedContactIds:['']},false], ['invalid-id',{selectedContactIds:[1]},false], ['object-id',{selectedContactIds:[{}]},false],
    ['max-ids',{selectedContactIds:Array.from({length:100},(_,i)=>String(i))},true], ['too-many-ids',{selectedContactIds:Array.from({length:101},(_,i)=>String(i))},false],
    ['null-source',{sourceBlockId:null},false], ['empty-source',{sourceBlockId:''},false], ['numeric-source',{sourceBlockId:1},false],
    ['max-id',{selectedContactIds:[text(200)]},true], ['long-id',{selectedContactIds:[text(201)]},false],
    ['max-source',{sourceBlockId:text(200)},true], ['long-source',{sourceBlockId:text(201)},false],
  ]) add(`contact-selection-${name}`,'contactDirectory',{entries:[],...settings},accepted)
  add('map-missing-required','contactMap',{title:'Карта'},false)
  add('map-null-address','contactMap',{...map,address:null},false)
  add('map-empty-allowed','contactMap',{title:'',address:'',mapUrl:'',routeUrl:''},true)
  // Additional shared envelope and style rules. Preserve explicit name:null as on the server.
  for (const version of [1,2]) {
    const b = block(version,'text',{},'target')
    cases.push({name:`null-version-v${version}`,document:{schemaVersion:null,blocks:[b]},accepted:false})
    cases.push({name:`null-name-v${version}`,document:{schemaVersion:version,blocks:[{...b,name:null}]},accepted:true})
    for (const [label,width,accepted] of [['ascii','12.5rem',true],['unicode-digits','١٢px',false]]) {
      const styled = version===1 ? {...b,settings:{width}} : {...b,style:{width}}
      cases.push({name:`width-${label}-v${version}`,document:{schemaVersion:version,blocks:[styled]},accepted})
    }
  }
  return cases
}
