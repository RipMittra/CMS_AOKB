import { fallbackSha256 } from './cryptoCompat.js'

// Stable aliases for existing publications. Never derive links from editable titles.
const tabs = new Map(Object.entries({
  "block-7962cda5-485c-4510-9294-b8f76595573f": "tab",
  "block-f06b7ee8-9307-408e-9a6f-a963305efca8": "place",
  "transfer-2c06340f3044f5c4099a": "tab",
  "v3-care": "care",
  "about-history-periods": "period",
  "v3-about": "tab",
  "v3-rights": "tab",
  "v3-history": "tab",
  "v3-structure": "tab",
  "v3-documents": "tab",
  "v3-patients": "tab",
  "v3-prevention": "tab",
  "v3-pregnancy": "tab",
  "topics-specialists": "tab",
  "sp-archive": "tab"
}))
const values = new Map(Object.entries({
  "block-1b41862f-0753-455b-8a14-d22c379df358": "units",
  "block-8f99dd7f-9438-4daf-8c99-5b2c8351d978": "directions",
  "block-2c6d68e2-a0fb-443f-b059-f5f606010dc6": "paid-services",
  "block-579d494d-dfdd-4f2f-bc11-13f6e8aac993": "requisites",
  "block-1341a5eb-bca9-42e4-b96a-a40a1bfcbff5": "hospital",
  "block-9cd8b61b-483a-4351-99bd-7f5feade99fb": "opc",
  "transfer-fba602725b3ca1c20c07": "services",
  "transfer-8c6bb00d993f06035b8a": "departments"
}))
const catalogs = new Map([
  ['perinatal-import-2','center'], ['patients-catalog','material'],
  ['transfer-e9b6de478b4a843666d4','unit'],
])
const digest = id => fallbackSha256(new TextEncoder().encode(id)).slice(0,16)
export const tabKey = id => tabs.get(id) ?? 't-' + digest(id)
export const publicId = id => values.get(id) ?? (/^[a-z0-9][a-z0-9-]{0,23}$/.test(id) ? id : '~' + digest(id))
export const contactId = (block,entry) => 'contact-' + digest(block + '\0' + entry)
export function catalogKeys(id) {
  const entry = catalogs.get(id) ?? 'c-' + digest(id)
  return {entry, tab:entry+'-tab', detail:entry+'-detail'}
}
export function topicQuery(topic) {
  return Object.fromEntries([...(topic.parents ?? []),[topic.tabId,topic.id]]
    .map(([block,panel]) => [tabKey(block), publicId(panel)]))
}

function unpack(hex) {
  return hex.split('-').map(x => String.fromCodePoint(parseInt(x,16))).join('')
}
function convert(key,value) {
  if (typeof value !== 'string') return
  try {
    if (/^tab_[a-f0-9]{1,6}(?:-[a-f0-9]{1,6})*$/.test(key)) {
      const block = unpack(key.slice(4))
      // These routes still need PublishedPage's cross-page bookmark redirects.
      if (block === 'topics-about' || block === 'topics-patients') return
      return [tabKey(block),publicId(value)]
    }
    const match = /^catalog-(.+?)(-tab|-detail)?$/.exec(key)
    if (match) return [catalogKeys(match[1]).entry + (match[2] ?? ''),publicId(value)]
  } catch { /* Invalid legacy code point. Leave the URL untouched. */ }
}
export function compactQuery(query) {
  const result = {...query}
  for (const [key,value] of Object.entries(query)) {
    const pair = convert(key,value)
    if (!pair) continue
    delete result[key]
    if (!Object.hasOwn(result,pair[0])) result[pair[0]] = pair[1]
  }
  return result
}
export function compactUrl(url) {
  if (typeof url !== 'string' || !/^\/(?![\/\\])/.test(url)) return url
  if (url === '/about/?tab_74-6f-70-69-63-73-2d-61-62-6f-75-74=about-media#section-about-media-article-0') return '/about/reviews/'
  const hash = url.indexOf('#')
  const base = hash < 0 ? url : url.slice(0,hash)
  let fragment = url.slice(base.length)
  const contact = /^#contact-([a-f0-9-]+)--([a-f0-9-]+)$/.exec(fragment)
  if (contact) {
    try { fragment = '#' + contactId(unpack(contact[1]),unpack(contact[2])) }
    catch { return url }
  }
  const pos = base.indexOf('?')
  if (pos < 0) return base + fragment
  const parts = base.slice(pos+1).split('&').map(part => {
    const [key,value] = new URLSearchParams(part).entries().next().value ?? []
    const pair = convert(key,value)
    return pair ? pair.join('=') : part
  })
  return base.slice(0,pos+1) + parts.join('&') + fragment
}

// Project published data into a display copy. Never persist rewritten HTML.
export function displayLinks(value, field='') {
  if (Array.isArray(value)) return value.map(item => displayLinks(item))
  if (value && typeof value === 'object')
    return Object.fromEntries(Object.entries(value).map(([k,v]) => [k,displayLinks(v,k)]))
  if (typeof value !== 'string') return value
  if (/url$|^(to|href|link)$/i.test(field)) return compactUrl(value)
  if (value.includes('href=')) return value.replace(/(\bhref=)(["'])(\/[^"'<>]*)\2/gi,
    (_,attr,q,url) => attr+q+compactUrl(url.replaceAll('&amp;','&')).replaceAll('&','&amp;')+q)
  return value
}
