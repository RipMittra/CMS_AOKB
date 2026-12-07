// Disposable UI fixture, written only to build output. No CMS or local draft writes.
import {writeFile} from 'node:fs/promises'
const blocks=[
  {id:'qa-title',type:'heading',settings:{text:'Техническая проверка разделов',level:'h1'}},
  {id:'qa-tiles',type:'infoTiles',settings:{title:'Проверочный каталог',searchable:true,filterable:true,columns:3,items:[
    {id:'qa-a',title:'Тестовая карточка А',description:'Проверка поиска по описанию: альфа.',category:'Группа А',visualType:'icon',icon:'information',actionType:'internal',actionUrl:'/departments/test-alpha/'},
    {id:'qa-b',title:'Тестовая карточка Б',description:'Проверка ручного порядка.',category:'Группа Б',actionType:'none'},
    {id:'qa-c',title:'Тестовая карточка В',description:'Небезопасная ссылка должна быть неактивна.',category:'Группа А',actionType:'external',actionUrl:'javascript:alert(1)'},
  ]}},
  {id:'qa-directory',type:'contactDirectory',settings:{title:'Проверочный справочник',siteContacts:false,searchable:true,entries:[
    {id:'entry-a',name:'Тестовый контакт А',group:'Группа А',address:'',hours:'',phone:'',email:'qa@example.invalid'},
    {id:'entry-b',name:'Тестовый контакт Б',group:'Группа Б',address:'',hours:'',phone:'',email:''},
  ]}},
]
const payload=JSON.stringify(blocks).replaceAll('<','\\u003c')
await writeFile(new URL('../.output/public/__qa-sections.html',import.meta.url),`<!doctype html><html lang="ru"><meta charset="utf-8"><title>Техническая проверка разделов</title><style>body{margin:12px;background:#edf2f7;font:16px system-ui}button{padding:10px;margin:0 8px 10px 0}iframe{display:block;border:1px solid #94a3b8;background:white;width:calc(100vw - 28px);height:1600px}p{margin:6px 0}</style><p>Техническая проверка. Данные вымышлены и не описывают организацию.</p><button onclick="frame.style.width='calc(100vw - 28px)'">Компьютер</button><button onclick="frame.style.width='390px'">Телефон 390 px</button><iframe id="frame" title="Предпросмотр разделов" src="/builder-preview"></iframe><script>const blocks=${payload};window.addEventListener('message',event=>{if(event.origin===location.origin && event.source===frame.contentWindow && event.data?.channel==='aokb-builder-preview')frame.contentWindow.postMessage({channel:'aokb-builder-preview',type:'state',blocks,cleanPreview:true},location.origin)});frame.onload=()=>frame.contentWindow.postMessage({channel:'aokb-builder-preview',type:'state',blocks,cleanPreview:true},location.origin)</script></html>`)
console.log('Preview fixture: /__qa-sections.html')
