import type { Block, PageDocument } from '../app/types/document'
const table:Block = { id:'t',type:'table',name:'Таблица',data:{rows:[['a']]},style:{width:'100%'},responsive:{} }
const page:PageDocument = {schemaVersion:2,blocks:[table]}
// @ts-expect-error Only the current document version is writable.
const old:PageDocument = {schemaVersion:1,blocks:[]}
// @ts-expect-error Table cells must contain strings.
const invalid:Block = {id:'x',type:'table',name:'Bad',data:{rows:[[12]]},style:{},responsive:{}}
void [page,old,invalid]
