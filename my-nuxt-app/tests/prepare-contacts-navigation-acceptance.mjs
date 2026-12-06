// Disposable browser fixture in build output only. Never writes CMS or drafts.
import {readFile,writeFile} from 'node:fs/promises'
import {toEditorBlocks} from '../app/shared/pageDocument.js'
import {contactAnchor} from '../app/shared/contactDirectory.js'
import {tabQueryKey} from '../app/shared/contentNavigation.js'
import {validateBlockTree} from '../app/shared/blocks/tree.js'
const actual=toEditorBlocks(JSON.parse(await readFile(new URL('../../storage/backups/contacts_review_20261130_070852/review-document.json',import.meta.url),'utf8')))
const entry=(id,name)=>({id,name,address:'Проверочный адрес',hours:'',phone:'+7 (4162) 12-34-56',email:''})
const dir={id:'qa-directory',type:'contactDirectory',settings:{title:'Проверочный справочник',searchable:true,entries:[entry('alpha','Проверочный контакт Альфа'),entry('beta','Проверочный контакт Бета'),entry('gamma','Проверочный контакт Гамма'),entry('delta','Проверочный контакт Дельта')]}}
const inner={id:'qa-inner',type:'tabs',children:[
  {id:'qa-inner-a',type:'section',settings:{title:'Внутренняя А'},children:[]},
  {id:'qa-inner-b',type:'section',settings:{title:'Внутренняя Б'},children:[dir]},
]}
const outer={id:'qa-outer',type:'tabs',children:[
  {id:'qa-outer-a',type:'section',settings:{title:'Основная А'},children:[]},
  {id:'qa-outer-b',type:'section',settings:{title:'Основная Б'},children:[inner]},
  {id:'qa-hidden',type:'section',hidden:true,settings:{title:'Скрытая вкладка'},children:[{...dir,id:'qa-secret'}]},
]}
const validation=validateBlockTree([...actual,outer])
if(!validation.valid)throw Error(validation.errors.join('; '))
const payload=JSON.stringify({blocks:[...actual,outer],outerKey:tabQueryKey(outer.id),innerKey:tabQueryKey(inner.id),alpha:contactAnchor(dir.id,'alpha'),beta:contactAnchor(dir.id,'beta'),secret:contactAnchor('qa-secret','alpha')}).replaceAll('<','\\u003c')
const html=`<!doctype html><html lang="ru"><meta charset="utf-8"><title>Приёмка навигации контактов</title><style>body{font:16px system-ui;margin:16px}button{padding:10px;margin:4px}iframe{width:100%;height:1050px;border:1px solid #999}pre{white-space:pre-wrap}</style><h1>Изолированная приёмка контактов</h1><p>Копия подготовленного документа и вымышленные проверочные записи. CMS не изменяется.</p><button id="run">Запустить приёмку</button><pre id="result">Готово к проверке</pre><iframe id="frame" title="Предпросмотр контактов" src="/builder-preview"></iframe><script>
const fixture=${payload};
const frame=document.getElementById('frame'),output=document.getElementById('result');
let loads=0,results=[],errors=[],running=false,clean=true,selectedId=null;
const attached=new WeakSet();
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
function attach(){
  const w=frame.contentWindow;
  if(attached.has(w.document)){send();return;}
  attached.add(w.document);loads++;
  w.addEventListener('error',e=>errors.push(String(e.message)));
  w.addEventListener('unhandledrejection',e=>errors.push(String(e.reason)));
  send();
}
function send(){frame.contentWindow.postMessage({channel:'aokb-builder-preview',type:'state',blocks:fixture.blocks,cleanPreview:clean,selectedId},location.origin)}
window.addEventListener('message',e=>{if(e.origin===location.origin&&e.source===frame.contentWindow&&e.data?.channel==='aokb-builder-preview'&&e.data.type==='ready')attach()});
frame.onload=attach;
const d=()=>frame.contentDocument;
const w=()=>frame.contentWindow;
const url=()=>new URL(w().location.href);
const visible=element=>Boolean(element?.getClientRects().length);
const tab=(label)=>Array.from(d().querySelectorAll('[role=tab]')).find(e=>visible(e)&&e.textContent.trim()===label);
const active=label=>tab(label)?.getAttribute('aria-selected')==='true';
async function until(predicate,message){for(let i=0;i<100;i++){if(predicate())return;await pause(80)}throw Error(message)}
function record(name,detail){results.push({name,passed:true,...detail});output.textContent=JSON.stringify({status:'running',results,errors},null,2)}
async function check(name,fn){await fn();record(name)}
async function click(label){const el=tab(label);if(!el)throw Error('Вкладка не найдена: '+label);el.click();await pause(150)}
async function go(query='',hash=''){const before=loads;frame.src='/builder-preview'+query+hash;await until(()=>loads>before&&d()?.querySelector('[data-render-block="qa-outer"]'),'Fixture did not load');await pause(250)}
const require=(value,message)=>{if(!value)throw Error(message)};
document.getElementById('run').onclick=async()=>{
 if(running)return;running=true;results=[];errors=[];document.getElementById('run').disabled=true;
 try{
  await until(()=>tab('Основная А'),'Fixture not ready');
  const initialLoads=loads;
  await check('Выбор внешней и вложенной вкладки отражается в адресе',async()=>{
    await click('Основная Б');await click('Внутренняя Б');
    require(url().searchParams.get(fixture.outerKey)==='qa-outer-b','Outer query missing');
    require(url().searchParams.get(fixture.innerKey)==='qa-inner-b','Inner query missing');
    require(active('Основная Б')&&active('Внутренняя Б'),'Wrong active tabs');
  });
  await check('Назад и вперёд восстанавливают вкладки без загрузки документа',async()=>{
    w().history.back();await until(()=>active('Внутренняя А'),'Back failed');
    w().history.back();await until(()=>active('Основная А'),'Outer back failed');
    w().history.forward();await until(()=>active('Основная Б'),'Forward failed');
    w().history.forward();await until(()=>active('Внутренняя Б'),'Inner forward failed');
    require(loads===initialLoads,'Document reloaded');
  });
  await check('Адрес с параметрами восстанавливается после перезагрузки',async()=>{
    const u=url();await go(u.search,u.hash);require(active('Основная Б')&&active('Внутренняя Б'),'Reload lost selection');
  });
  await check('Прямая ссылка раскрывает вложенные вкладки вопреки параметрам',async()=>{
    await go('?keep=1&'+fixture.outerKey+'=qa-outer-a','#'+fixture.alpha);
    await until(()=>active('Основная Б')&&active('Внутренняя Б'),'Deep link did not open ancestors');
    await until(()=>d().activeElement?.id===fixture.alpha,'Contact not focused');
    const rect=d().getElementById(fixture.alpha).getBoundingClientRect();
    require(rect.top>=-2&&rect.top<w().innerHeight,'Contact outside viewport');
  });
  await check('Соседняя внутренняя вкладка после прямой ссылки сохраняет родителя',async()=>{
    await click('Внутренняя А');require(active('Основная Б')&&active('Внутренняя А'),'Parent collapsed');
    require(!url().hash&&url().searchParams.get('keep')==='1','Fragment/query not preserved correctly');
    w().history.back();await until(()=>active('Внутренняя Б')&&url().hash==='#'+fixture.alpha,'Back to contact failed');
  });
  await check('Ссылка снимает фильтр поиска и фокусирует нужную запись',async()=>{
    const input=d().querySelector('[data-render-block="qa-directory"] input');
    input.value='несуществующий контакт';input.dispatchEvent(new (w().Event)('input',{bubbles:true}));await pause(100);
    require(!d().getElementById(fixture.beta),'Search did not filter');
    w().location.hash=fixture.beta;
    await until(()=>input.value===''&&d().activeElement?.id===fixture.beta,'Filter/focus not restored');
  });
  await check('Переход к контакту сохраняет параметры адреса',async()=>{
    w().location.hash=fixture.alpha;
    await until(()=>url().hash==='#'+fixture.alpha,'Card link failed');
    require(url().searchParams.get('keep')==='1','Other parameter lost');
  });
  await check('Стрелки, Home и End переключают вкладки и сохраняют фокус',async()=>{
    const key=async(name)=>{const target=tab(active('Внутренняя А')?'Внутренняя А':'Внутренняя Б');target.focus();target.dispatchEvent(new (w().KeyboardEvent)('keydown',{key:name,bubbles:true,cancelable:true}));await pause(150)};
    await key('Home');require(active('Внутренняя А'),'Home failed');
    await key('ArrowRight');require(active('Внутренняя Б'),'ArrowRight failed');
    await key('ArrowLeft');require(active('Внутренняя А'),'ArrowLeft failed');
    await key('End');require(active('Внутренняя Б')&&d().activeElement===tab('Внутренняя Б'),'End/focus failed');
  });
  await check('Неизвестные и повторные параметры не раскрывают скрытое',async()=>{
    await go('?'+fixture.outerKey+'=qa-hidden','#'+fixture.secret);
    require(active('Основная А')&&!tab('Скрытая вкладка'),'Hidden panel opened');
    await go('?'+fixture.outerKey+'=qa-outer-b&'+fixture.outerKey+'=qa-outer-a','#contact-invalid');
    require(active('Основная А'),'Repeated parameter did not use safe fallback');
  });
  await check('Реальный документ раздела: вкладки и отсутствие карты в подвале',async()=>{
    const real=fixture.blocks.find(b=>b.type==='tabs'&&b.id!=='qa-outer');
    require(real,'Real document tabs missing');
    const label=real.children.find(p=>!p.hidden).settings.title;
    require(tab(label),'Real document panel missing');
    require(d().querySelector('footer')&&!d().querySelector('footer iframe'),'Footer map present or footer missing');
  });
  await check('Переключение всех основных вкладок подготовленного раздела',async()=>{
    const real=fixture.blocks.find(b=>b.type==='tabs'&&b.id!=='qa-outer');
    const buttons=Array.from(d().querySelector('[data-render-block="'+real.id+'"]').querySelector('[role=tablist]').querySelectorAll('button'));
    for(const button of buttons){button.click();await pause(150);require(button.getAttribute('aria-selected')==='true','Real tab failed: '+button.textContent)}
  });
  await check('Прямая ссылка на контакт платных услуг из подготовленного документа',async()=>{
    const real=fixture.blocks.find(b=>b.type==='tabs'&&b.id!=='qa-outer');
    const paid=real.children.find(p=>p.settings.title==='Платные услуги');
    const directory=paid.children.find(b=>b.type==='contactDirectory');
    const part=value=>Array.from(String(value),char=>char.codePointAt(0).toString(16)).join('-');
    const hash='#contact-'+part(directory.id)+'--'+part(directory.settings.entries[0].id);
    await go('',hash);
    await until(()=>active('Платные услуги')&&d().activeElement?.id===hash.slice(1),'Real contact link failed');
  });
  await check('Режим редактора открывает выбранный блок без изменения URL',async()=>{
    const before=url().href;clean=false;selectedId='qa-directory';send();
    await until(()=>active('Основная Б')&&active('Внутренняя Б'),'Editor selection not opened');
    require(url().href===before,'Editor URL changed');
    clean=true;selectedId=null;send();await pause(150);
  });
  await check('Мобильная ширина 390 px без горизонтального переполнения',async()=>{
    frame.style.width='390px';await pause(250);
    require(d().documentElement.scrollWidth<=d().documentElement.clientWidth+1,'Horizontal overflow');
    frame.style.width='100%';
  });
  require(!errors.length,'Browser errors: '+errors.join('; '));
  output.textContent=JSON.stringify({status:'passed',total:results.length,results,errors,documentLoads:loads},null,2);
 }catch(e){output.textContent=JSON.stringify({status:'failed',total:results.length,results,error:String(e),errors,documentLoads:loads},null,2)}
 finally{running=false;document.getElementById('run').disabled=false}
};
</script></html>`
await writeFile(new URL('../.output/public/__qa-contacts-navigation.html',import.meta.url),html)
console.log('Prepared disposable /__qa-contacts-navigation.html')


