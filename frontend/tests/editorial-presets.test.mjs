import {test} from 'node:test'
import assert from 'node:assert/strict'
import {createPresetBlocks,getPagePresets} from '../app/shared/pagePresets.js'
import {writeDocument} from '../app/shared/pageDocument.js'

test('editorial templates are explicit reusable compositions of existing blocks',()=>{
  let serial=0
  for(const id of ['editorialArticle','photoGroup']){
    assert.ok(getPagePresets().some(p=>p.id===id))
    const first=createPresetBlocks(id,()=>`one-${++serial}`)
    const second=createPresetBlocks(id,()=>`two-${++serial}`)
    assert.doesNotThrow(()=>writeDocument(first))
    assert.doesNotThrow(()=>writeDocument(second))
    first[0].settings.title='Changed'
    assert.notEqual(first[0].settings.title,second[0].settings.title)
    assert.notEqual(first[0].id,second[0].id)
  }
  const gallery=createPresetBlocks('photoGroup',()=>`photo-${++serial}`)[0]
  assert.equal(gallery.type,'columns3')
  assert.equal(gallery.settings.presentation,'gallery')
  assert.equal(gallery.children.length,3)
  assert.ok(gallery.children.every(b=>b.type==='image'&&b.settings.openOriginal===true))
})
