// Run only against the disposable PostgreSQL QA server and production Nuxt build.
import assert from 'node:assert/strict'
import { writeFile } from 'node:fs/promises'
const base=process.env.SSR_TEST_ORIGIN || 'http://127.0.0.1:3007'
const apiBase=process.env.SSR_QA_BACKEND || 'http://127.0.0.1:8008'
const checks=[]
for (const [i,path] of ['/', '/patients/guide/', '/services/', '/centers/', '/contacts/'].entries()) {
  const response=await fetch(base+path)
  const html=await response.text()
  assert.equal(response.status,200,`${path}: ${html.slice(0,300)}`)
  const visible=html.replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi,'')
  assert.ok(!visible.includes('published-title'),`${path}: automatic page heading returned`)
  assert.ok(visible.includes(`PUBLIC_BODY_${i}`),`${path}: body absent from SSR HTML`)
  assert.ok(html.includes(`<title>PUBLIC_SEO_${i}</title>`))
  assert.ok(html.includes(`PUBLIC_DESCRIPTION_${i}`))
  assert.ok(!html.includes('DRAFT_ONLY'),`${path}: draft leaked`)
  checks.push(`${path}: SSR body/SEO, no automatic heading, no draft in HTML or payload`)
}
for (const path of ['/does-not-exist/','/patients/missing/']) {
  const response=await fetch(base+path)
  assert.equal(response.status,404,path)
  assert.ok(!(await response.text()).includes('DRAFT_ONLY'))
  checks.push(`${path}: 404`)
}
const nested=await fetch(base+'/patients/guide/')
assert.equal(nested.status,200)
checks.push('nested direct reload: 200')
// Login only to change the disposable publication; public checks above are anonymous.
const cookies=new Map()
async function api(path,options={}) {
  const response=await fetch(apiBase+path,{...options,headers:{'Content-Type':'application/json',
    Origin:base,Cookie:[...cookies].map(([k,v])=>`${k}=${v}`).join('; '),
    ...(cookies.has('csrftoken')?{'X-CSRFToken':cookies.get('csrftoken')}:{}),...options.headers}})
  for (const cookie of response.headers.getSetCookie()) { const [key,...value]=cookie.split(';')[0].split('='); cookies.set(key,value.join('=')) }
  const body=await response.json()
  assert.ok(response.ok,JSON.stringify(body))
  return body
}
await api('/api/auth/csrf/')
await api('/api/auth/login/',{method:'POST',body:JSON.stringify({username:'cms-qa',password:'qa-only-local-2026'})})
const list=await api('/api/cms/pages/')
const page=list.find(p=>p.publication.path==='/patients/guide/')
await api(`/api/cms/pages/${page.id}/unpublish/`,{method:'POST',body:JSON.stringify({operation_id:crypto.randomUUID(),expected_publication_version:page.publication.version})})
const removed=await fetch(base+'/patients/guide/')
assert.equal(removed.status,404)
assert.ok(!(await removed.text()).includes('DRAFT_ONLY'))
checks.push('unpublish: next anonymous request returns 404, no cached page or draft fallback')
await writeFile(new URL('../../../tmp/cms-ssr-check.json',import.meta.url),JSON.stringify({checks,success:true},null,2))
console.log(checks.join('\n'))
