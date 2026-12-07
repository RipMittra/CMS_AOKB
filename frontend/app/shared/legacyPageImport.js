import { cmsFingerprint } from '../stores/cmsBackend.js'
export async function appendLegacyPages(pages, originals) {
  let added=0
  for (const original of originals) {
    const content=cmsFingerprint({...original,slug:original.slug || original.id})
    const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(`${original.id}:${content}`))
    const key=Array.from(new Uint8Array(bytes),x=>x.toString(16).padStart(2,'0')).join('')
    if (pages.some(p=>p.legacyImportKey===key || cmsFingerprint(p)===content)) continue
    pages.push({id:`legacy-${crypto.randomUUID()}`,title:original.title,slug:original.slug || original.id,
      parent:original.parent ?? null,seoTitle:original.seoTitle || '',seoDescription:original.seoDescription || '',
      blocks:structuredClone(original.blocks),legacyImportKey:key})
    added++
  }
  return added
}
