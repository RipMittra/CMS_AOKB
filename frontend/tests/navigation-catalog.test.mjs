import test from 'node:test'
import assert from 'node:assert/strict'
import { createPresetBlocks } from '../app/shared/pagePresets.js'
import { createLayout } from '../app/shared/blocks/layouts.js'
import { insertBlock, moveBlock, getMoveDestinations, validateBlockTree, MAX_BLOCK_DEPTH } from '../app/shared/blocks/tree.js'
import { writeDocument, toEditorBlocks, readDocument } from '../app/shared/pageDocument.js'
import { catalogEntries, catalogDetails, resolveCatalogSelection, catalogQueryKeys } from '../app/shared/blocks/navigationCatalog.js'
import { sanitizeRichText } from '../app/utils/sanitize.ts'

test('site theme keeps text structure and links while ignoring pasted visual styles; legacy rendering stays compatible', () => {
  const html='<p style="text-align:right"><strong>Текст</strong> <span data-text-color="#ff0000" style="color:#ff0000">цвет</span> <a href="/contacts/">Контакты</a></p>'
  const themed = sanitizeRichText(html,true)
  assert.ok(themed.includes('<strong>Текст</strong>'))
  assert.ok(themed.includes('href="/contacts/"'))
  assert.ok(!themed.includes('style='))
  assert.ok(!themed.includes('data-text-color'))
  assert.ok(sanitizeRichText(html).includes('text-align:right'))
})

test('centers preset supports independently editable content at maximum useful depth and v2 roundtrip', () => {
  const blocks = createPresetBlocks('centers')
  const catalog = blocks[1], entry = catalog.children[0], detail = entry.children.find(row => row.type === 'catalogDetail')
  let tree = insertBlock(blocks,createLayout('section','section'),detail.id)
  tree = insertBlock(tree,createLayout('textImage','pair'),'section')
  const doc = writeDocument(tree)
  assert.deepEqual(writeDocument(toEditorBlocks(doc)),doc)
  assert.equal(validateBlockTree(tree).valid,true)
  const second = createPresetBlocks('centers')
  assert.notEqual(second[1].children[0].id,entry.id)
})
test('catalog records cannot be detached, interchanged, or moved to arbitrary sections', () => {
  const blocks = createPresetBlocks('centers'), catalog = blocks[1], entry = catalog.children[0], detail = entry.children.find(row => row.type === 'catalogDetail')
  assert.throws(() => moveBlock(blocks,detail.id,null))
  assert.ok(getMoveDestinations(blocks,detail.id).every(target => target.parentId !== null))
  assert.throws(() => moveBlock(blocks,detail.id,catalog.id))
  assert.throws(() => insertBlock(blocks,{id:'text',type:'text',settings:{}},catalog.id))
  assert.equal(validateBlockTree([{...entry}]).valid,false)
})
test('selection recovers from deleted, hidden and foreign records without leaking another center detail', () => {
  const catalog = createPresetBlocks('centers')[1], entry = catalog.children[0], detail = entry.children.find(row => row.type === 'catalogDetail')
  assert.equal(resolveCatalogSelection(catalog,{entry:entry.id,detail:detail.id}).detail.id,detail.id)
  assert.equal(resolveCatalogSelection(catalog,{entry:'missing',detail:'foreign'}).detail,null)
  detail.hidden = true
  assert.ok(!catalogDetails(entry).some(row => row.id === detail.id))
  assert.equal(resolveCatalogSelection(catalog,{detail:detail.id}).detail,null)
  entry.hidden = true
  assert.equal(catalogEntries(catalog).length,0)
  assert.equal(resolveCatalogSelection(catalog).entry,null)
  assert.notDeepEqual(catalogQueryKeys('one'),catalogQueryKeys('two'))
})
test('v1 and v2 reject excessive nesting; catalog source is explicit and validated', () => {
  let node={id:'leaf',type:'text',settings:{}}
  for(let i=0;i<=MAX_BLOCK_DEPTH;i++) node={...createLayout('section',`s${i}`),children:[node]}
  assert.throws(() => writeDocument([node]))
  const doc=writeDocument(createPresetBlocks('centers'))
  doc.blocks[1].data.source='unimplemented-api'
  assert.throws(() => readDocument(doc))
  for (const settings of [null,[],{source:'other'},{searchable:1}]) {
    assert.equal(validateBlockTree([{id:'bad',type:'catalog',settings}]).valid,false)
  }
  let empty=createLayout('section','empty')
  for(let i=0;i<MAX_BLOCK_DEPTH;i++) empty={...createLayout('section',`empty-${i}`),children:[empty]}
  assert.deepEqual(writeDocument(toEditorBlocks(writeDocument([empty]))),writeDocument([empty]))
})
