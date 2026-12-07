// Real imported content: read-only HTTP acceptance, never edits browser or server data.
import assert from 'node:assert/strict'
import {readFile,writeFile} from 'node:fs/promises'
const source=JSON.parse(await readFile(new URL('../../отчёты/IMPORTED_PAGES_ACCEPTANCE_2026-11-23.json',import.meta.url),'utf8'))
const origin=process.env.ACCEPTANCE_ORIGIN || 'http://127.0.0.1:3007'
const results=[]
for (const page of source.pages) {
  const response=await fetch(origin+page.path,{headers:{Accept:'text/html'}})
  const html=await response.text()
  assert.equal(response.status,200,`${page.path}: ${html.slice(0,250)}`)
  const visible=html.replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi,'')
  assert.ok(!visible.includes('published-title'),`${page.path}: automatic page heading returned`)
  for (const block of page.content.blocks) {
    if (!block.hidden) assert.ok(visible.includes(`data-block-id="${block.id}"`) || visible.includes(`data-render-block="${block.id}"`),`${page.path}: block ${block.id} absent from initial HTML`)
  }
  assert.ok(!html.includes('ACCEPTANCE_DRAFT_ONLY') && !html.includes('STALE_ACCEPTANCE_CHANGE'))
  const publication=await (await fetch(origin+'/_cms-public/page?path='+encodeURIComponent(page.path))).json()
  assert.deepEqual(publication.content,page.content)
  assert.equal(publication.title,page.title)
  assert.equal(publication.publication_version,page.publication_version)
  const reload=await fetch(origin+page.path)
  assert.equal(reload.status,200)
  results.push({path:page.path,status:200,no_automatic_heading:true,ssr_blocks:true,content_matches:true,reload:true})
}
const missing=await fetch(origin+'/patients/acceptance-missing-page/',{headers:{Accept:'text/html'}})
assert.equal(missing.status,404)
const home=await fetch(origin+'/',{headers:{Accept:'text/html'}})
results.push({path:'/',status:home.status,note:'read-only check; existing homepage not reassigned'})
await writeFile(new URL('../../../tmp/imported-pages-http-result.json',import.meta.url),JSON.stringify({results,missing_status:missing.status,success:true},null,2))
console.log(JSON.stringify({results,missing_status:missing.status,success:true},null,2))
