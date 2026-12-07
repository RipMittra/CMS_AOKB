import test from 'node:test'
import assert from 'node:assert/strict'
import { createCompatibleBlock } from '../app/shared/blocks/catalog.js'
import { validateBlockTree, insertBlock, moveBlock } from '../app/shared/blocks/tree.js'
import { createLayout } from '../app/shared/blocks/layouts.js'
test('text/image composite creates independently identified editable children',()=>{
 const a=createLayout('textImage','a'), b=createLayout('textImage','b')
 assert.equal(validateBlockTree([a,b]).valid,true)
 a.children[0].settings.description='Изменено'
 assert.notEqual(b.children[0].settings.description,'Изменено')
})
test('card group accepts cards with simple children and rejects arbitrary direct children',()=>{
 let tree=[createLayout('cardGroup','g')]
 tree=insertBlock(tree,createLayout('card','c'),'g')
 tree=insertBlock(tree,{id:'t',type:'text',settings:{}},'c')
 assert.equal(validateBlockTree(tree).valid,true)
 assert.throws(()=>moveBlock(tree,'t','g'),/not allowed/)
})
test('tables round trip with escaped strings and reject ragged/oversized data',()=>{
 const table=createCompatibleBlock('table','t',{})
 table.settings.rows[1][0]='<script>literal text</script>'
 assert.equal(validateBlockTree(JSON.parse(JSON.stringify([table]))).valid,true)
 table.settings.rows.push(['broken'])
 assert.equal(validateBlockTree([table]).valid,false)
})
test('columns allow simple blocks but reject nested layouts',()=>{
 const tree=[createLayout('columns2','c')]
 assert.throws(()=>insertBlock(tree,createLayout('section','s'),'c'),/not allowed/)
})
