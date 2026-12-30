import { phoneHref } from './contactLinks.js'
import { safeTileUrl } from './blocks/infoTiles.js'

export function isContactsPage(page) {
  return page?.draftPath ? /^\/contacts\/?$/.test(page.draftPath) : page?.slug === 'contacts' && !page.parent
}

export function contactLayout(settings, contactsPage) {
  return settings.contactLayout ?? (contactsPage ? 'tiles' : 'auto')
}

export function contactExtraLink(entry) {
  if(entry.showLink!==true || typeof entry.linkText!=='string' || !entry.linkText.trim())return null
  const href=safeTileUrl(entry.linkUrl)
  return href && href.length<=2048 ? {href,text:entry.linkText.trim()} : null
}

export function emailHref(value){
  const email=typeof value==='string'?value.trim():''
  return email.length<=254 && /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(email)
    ? `mailto:${encodeURIComponent(email).replace('%40','@')}` : undefined
}
export function filterContacts(entries,query){
  const rows=Array.isArray(entries)?entries:[]
  const term=String(query||'').trim().toLocaleLowerCase('ru')
  const digits=term.replace(/\D/g,'')
  return rows.filter(row=>!term || [row.name,row.address,row.hours,row.group,row.purpose,...contactMethods(row).flatMap(method=>[method.label,method.value])].some(value=>String(value||'').toLocaleLowerCase('ru').includes(term))
    || (/^[+\d\s()-]+$/.test(term) && digits && contactMethods(row).some(method=>method.kind==='phone' && method.value.replace(/\D/g,'').includes(digits))))
}

export function contactMethods(entry) {
  return Array.isArray(entry.methods) ? entry.methods : [
    ...(entry.phone ? [{kind:'phone',label:'',value:entry.phone}] : []),
    ...(entry.email ? [{kind:'email',label:'',value:entry.email}] : []),
  ]
}
export function contactMethodHref(method) {
  return method.kind==='phone' ? phoneHref(method.value) : method.kind==='email' ? emailHref(method.value) : undefined
}
export function hasContactContent(entry) {
  return [entry.name,entry.address,entry.hours,entry.purpose,...contactMethods(entry).map(method=>method.value)].some(value=>typeof value==='string' && value.trim())
}

// Injective encoding: arbitrary historic block IDs cannot collide after sanitizing.
const anchorPart = value => Array.from(String(value), character => character.codePointAt(0).toString(16)).join('-')
export function contactAnchor(blockId, entryId) {
  return blockId && entryId ? `contact-${anchorPart(blockId)}--${anchorPart(entryId)}` : undefined
}
export function identifyContacts(entries, createId = () => crypto.randomUUID()) {
  const seen = new Set()
  return entries.map(entry => {
    const id = entry.id && !seen.has(entry.id) ? entry.id : createId()
    seen.add(id)
    return { ...entry, id }
  })
}

export function publishedContactSource(blocks) {
  const directories=(blocks ?? []).filter(block=>!block.hidden && block.type==='contactDirectory' && block.settings?.siteContacts===true)
  // Multiple marked directories are ambiguous; do not pick a phone arbitrarily.
  return directories.length===1 ? directories[0].settings : null
}

// Shared by the live site and the editor preview; unsafe phones never become links.
export function siteContactPresentation(blocks) {
  const source = publishedContactSource(blocks)
  const contacts = (Array.isArray(source?.entries) ? source.entries : []).flatMap(entry => {
    return entry?.scope !== 'department' && typeof entry?.name === 'string' && entry.name.trim()
      ? contactMethods(entry).flatMap(method=>{
        const href=method.kind==='phone' ? phoneHref(method.value) : undefined
        return href ? [{label:[entry.name,method.label].filter(Boolean).join(' — '),phone:method.value,phoneLink:href.slice(4),inHeader:entry.inHeader===true,inFooter:entry.inFooter!==false}] : []
      }) : []
  })
  return { contacts, header:contacts.filter(row => row.inHeader),
    address:typeof source?.address === 'string' && source.address ? source.address : 'Адрес временно недоступен',
    available:Boolean(source) }
}

export function contactSourcePlacement(blocks, blockId) {
  let target = null
  function walk(rows, root=true, hidden=false) {
    for (const block of rows ?? []) {
      const excluded = hidden || block.hidden === true
      if (block.id === blockId && block.type === 'contactDirectory') target = {root,hidden:excluded}
      walk(block.children,false,excluded)
    }
  }
  walk(blocks)
  const sources = (blocks ?? []).filter(block => block.type === 'contactDirectory' && !block.hidden && block.settings?.siteContacts === true)
  return { found:Boolean(target), root:target?.root === true, hidden:target?.hidden === true,
    sourceCount:sources.length, canAssign:Boolean(target?.root && !target.hidden && !sources.some(block => block.id !== blockId)) }
}
