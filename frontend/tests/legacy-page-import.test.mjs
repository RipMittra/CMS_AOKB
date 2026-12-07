import {test} from 'node:test'
import assert from 'node:assert/strict'
import {appendLegacyPages} from '../app/shared/legacyPageImport.js'
import {loadPages} from '../app/stores/pageBuilderStorage.js'
test('new workspace does not create demonstration pages',()=>{
  assert.deepEqual(loadPages(),[])
})
test('repeated legacy import preserves edits without adding another copy',async()=>{
  const pages=[], original=[{id:'home',title:'Original',blocks:[]}]
  assert.equal(await appendLegacyPages(pages,original),1)
  pages[0].title='Edited locally'
  assert.equal(await appendLegacyPages(pages,original),0)
  assert.equal(pages.length,1)
  assert.equal(pages[0].title,'Edited locally')
})
test('equal content is skipped but same title with different content is retained',async()=>{
  const pages=[{id:'local',title:'Page',slug:'home',blocks:[]}]
  assert.equal(await appendLegacyPages(pages,[{id:'home',title:'Page',blocks:[]}]),0)
  assert.equal(await appendLegacyPages(pages,[{id:'home',title:'Changed',blocks:[]}]),1)
  assert.equal(pages.length,2)
})
