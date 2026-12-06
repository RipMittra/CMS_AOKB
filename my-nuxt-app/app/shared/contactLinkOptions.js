import { contactAnchor } from './contactDirectory.js'
export function contactLinkOptions(blocks) {
  const options=[]
  function visit(rows,labels=[]) {
    for(const block of rows ?? []) {
      if(block.hidden || block.type==='catalog')continue
      if(block.type==='contactDirectory')for(const entry of block.settings?.entries ?? []) {
        if(typeof entry.name!=='string' || !entry.name.trim() || !entry.id || !block.id)continue
        options.push({url:'/contacts/#'+contactAnchor(block.id,entry.id),label:entry.name,
          context:[...labels,block.settings.title,entry.address].filter(Boolean).join(' · ')})
      }
      visit(block.children,[...labels,...(block.type==='section' && block.settings?.title?[block.settings.title]:[])])
    }
  }
  visit(blocks)
  return options
}
