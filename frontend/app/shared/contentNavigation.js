import { publicId, contactId } from './publicUrls.js'
import { contactAnchor } from './contactDirectory.js'

// Encode arbitrary historic IDs without placing them in selectors or object paths.
export function tabQueryKey(blockId) {
  return 'tab_' + Array.from(String(blockId), char => char.codePointAt(0).toString(16)).join('-')
}

export function contactFromHash(blockId, entries, hash) {
  if (typeof hash !== 'string' || !hash.startsWith('#contact-')) return null
  return (entries ?? []).find(entry => entry.id && blockId && (contactAnchor(blockId,entry.id) === hash.slice(1) || contactId(blockId,entry.id) === hash.slice(1))) ?? null
}

export function panelForContact(panels, hash) {
  function contains(block) {
    if (block.hidden) return false
    if (block.type === 'contactDirectory' && (
      contactFromHash(block.id,block.settings?.entries,hash) ||
      (!block.settings?.siteContacts && block.settings?.contactMode === 'selected' &&
       contactFromHash(block.settings?.sourceBlockId,(block.settings?.selectedContactIds ?? []).map(id=>({id})),hash)))) return true
    return (block.children ?? []).some(contains)
  }
  return (panels ?? []).find(contains) ?? null
}

export function resolveContentPanel(panels, value, hash) {
  const visible = (panels ?? []).filter(panel => !panel.hidden)
  return panelForContact(visible,hash)
    ?? (typeof value === 'string' ? visible.find(panel => panel.id === value) ?? visible.find(panel => publicId(panel.id) === value) : null)
    ?? visible[0]
}

// Preserve opened ancestors when leaving a deep link for another nested tab.
export function contactTabSelections(blocks, hash) {
  const query = {}
  function visit(rows) {
    for (const block of rows ?? []) {
      if (block.hidden) continue
      if (block.type === 'tabs') {
        const panel = panelForContact(block.children,hash)
        if (panel) query[tabQueryKey(block.id)] = panel.id
      }
      visit(block.children)
    }
  }
  visit(blocks)
  return query
}
