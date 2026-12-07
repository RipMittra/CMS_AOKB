import test from 'node:test'
import assert from 'node:assert/strict'
import {ref} from 'vue'
import {directoryRecord,directoryChanges} from '../app/shared/blocks/medicalDirectory.js'
import {writeDocument,toEditorBlocks} from '../app/shared/pageDocument.js'
import {createLayout} from '../app/shared/blocks/layouts.js'
import {createDocumentController} from '../app/shared/documentController.js'
const fixture=()=>({id:'1a84542b-0602-5061-98b6-e428f8d308f5',kind:'center',title:'Center',summary:'Summary',draft_revision:1,
 content:writeDocument([{id:'text',type:'text',settings:{description:'Center text'}}]),departments:[{id:'558efe63-5708-5dbb-aa57-d44a89abb5b3',center_id:'1a84542b-0602-5061-98b6-e428f8d308f5',kind:'department',title:'Department',summary:'Department summary',hours:'24/7',draft_revision:1,content:writeDocument([{id:'detail-text',type:'text',settings:{description:'Department text'}}])}]})
test('directory import retains source references and separates content from department records',()=>{
 let n=0
 const row=directoryRecord(fixture(),()=>`block-${++n}`)
 const catalog={...createLayout('catalog','catalog'),children:[row]}
 assert.deepEqual(writeDocument(toEditorBlocks(writeDocument([catalog]))),writeDocument([catalog]))
 assert.equal(row.settings.directoryId,fixture().id)
 assert.equal(row.children[1].settings.unitHours,'24/7')
 assert.equal(directoryChanges(row).content.blocks.length,1)
 assert.equal(directoryChanges(row.children[1]).hours,'24/7')
})
test('duplicate linked center detaches all record references and undo restores source tree',()=>{
 let n=0
 const row=directoryRecord(fixture(),()=>`block-${++n}`)
 const catalog={...createLayout('catalog','catalog'),children:[row]}
 const pages=ref([{id:'page',blocks:[catalog]}])
 const controller=createDocumentController({pages,currentPageId:ref('page'),createId:()=>`copy-${++n}`,createBlock:()=>{}})
 const copy=controller.duplicate(row.id)
 assert.equal(copy.settings.directoryId,undefined)
 assert.equal(copy.children[1].settings.directoryId,undefined)
 assert.equal(copy.children[1].settings.unitHours,'24/7')
 controller.travel(-1)
 assert.equal(pages.value[0].blocks[0].children.length,1)
 assert.equal(pages.value[0].blocks[0].children[0].settings.directoryId,fixture().id)
})
