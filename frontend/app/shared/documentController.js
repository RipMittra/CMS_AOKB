import { computed, ref, watch } from 'vue'
import { findBlock, insertBlock, moveBlock, removeBlock, validateBlockTree } from './blocks/tree.js'
import { writeDocument } from './pageDocument.js'

const clone = value => JSON.parse(JSON.stringify(value))
function locate(nodes, id, parentId = null, ancestors = []) {
  for (let index = 0; index < nodes.length; index++) {
    const node = nodes[index]
    if (node.id === id) return { node, siblings:nodes, index, parentId, ancestors }
    const found = locate(node.children ?? [], id, node.id, [...ancestors,node])
    if (found) return found
  }
  return null
}

export function createDocumentController({ pages, currentPageId, createBlock, createId, historyLimit = 50 }) {
  const histories = new Map()
  const revision = ref(0)
  watch(pages, () => { revision.value++ }, { deep:true, flush:'sync' })
  function page(id = currentPageId.value) {
    const found = pages.value.find(item => item.id === id)
    if (!found) throw new Error('Страница не найдена')
    return found
  }
  function ensure(id) {
    const snapshot = JSON.stringify(page(id).blocks)
    let history = histories.get(id)
    // API hydration or cross-tab replacement starts a new baseline rather than
    // offering undo into a different remotely loaded document.
    if (!history || history.entries[history.index] !== snapshot) {
      history = { entries:[snapshot], index:0 }
      histories.set(id,history)
    }
    return history
  }
  function commit(next, id = currentPageId.value, group) {
    writeDocument(next)
    const result = validateBlockTree(next)
    if (!result.valid) throw new Error(result.errors.join('; '))
    const history = ensure(id)
    const snapshot = JSON.stringify(next)
    if (snapshot === history.entries[history.index]) return next
    const now = Date.now()
    const merge = group && group === history.group && now - history.lastEditAt < 750
      && history.index > 0 && history.index === history.entries.length - 1
    if (merge) {
      history.entries[history.index] = snapshot
    } else {
      history.entries.splice(history.index + 1)
      history.entries.push(snapshot)
      if (history.entries.length > historyLimit) history.entries.shift()
      history.index = history.entries.length - 1
    }
    history.group = group
    history.lastEditAt = now
    page(id).blocks = JSON.parse(snapshot)
    revision.value++
    return next
  }
  function editable(tree,id,unlock = false) {
    const location = locate(tree,id)
    if (!location) throw new Error('Блок не найден')
    if (location.ancestors.some(node => node.locked) || (!unlock && location.node.locked)) throw new Error('Блок или его родитель заблокирован')
    return location
  }
  function insert(info,parentId = null,index,id = currentPageId.value) {
    const tree = clone(page(id).blocks)
    if (parentId) editable(tree,parentId)
    const block = createBlock(info)
    if (['catalogEntry','catalogDetail'].includes(block.type) && info.recordTitle !== undefined) {
      if (typeof info.recordTitle !== 'string' || !info.recordTitle.trim() || info.recordTitle.length > 300) throw new Error('Некорректное название записи')
      block.settings = {...block.settings,title:info.recordTitle.trim()}
    }
    commit(insertBlock(tree,block,parentId,index),id)
    return block
  }
  function move(blockId,parentId = null,index,id = currentPageId.value) {
    const tree = clone(page(id).blocks)
    editable(tree,blockId)
    if (parentId) editable(tree,parentId)
    return commit(moveBlock(tree,blockId,parentId,index),id)
  }
  function update(blockId,transform,id = currentPageId.value,unlock = false,group) {
    const tree = clone(page(id).blocks)
    const at = editable(tree,blockId,unlock)
    const next = transform(at.node)
    if (next.id !== at.node.id || next.type !== at.node.type) throw new Error('Нельзя менять ID или тип существующего блока')
    at.siblings[at.index] = next
    return commit(tree,id,group)
  }
  function duplicate(blockId,id = currentPageId.value) {
    const tree = clone(page(id).blocks)
    const at = editable(tree,blockId)
    function fresh(node) {
      const result = { ...node,id:createId('block'),...(node.children ? { children:node.children.map(fresh) } : {}) }
      if (['catalogEntry','catalogDetail'].includes(result.type) && result.settings?.directoryId) {
        const {directoryId,directoryRevision,directoryPublishedRevision,...settings} = result.settings
        result.settings = settings
      }
      return result
    }
    const copy = fresh(at.node)
    copy.name = `${at.node.name || 'Блок'} (копия)`
    if (['catalogEntry','catalogDetail'].includes(copy.type)) {
      copy.settings = {...copy.settings,title:`${String(copy.settings?.title || at.node.name || 'Запись').slice(0,292)} (копия)`}
    }
    commit(insertBlock(tree,copy,at.parentId,at.index + 1),id)
    return copy
  }
  function remove(blockId,id = currentPageId.value) {
    const tree = clone(page(id).blocks)
    editable(tree,blockId)
    return commit(removeBlock(tree,blockId).blocks,id)
  }
  function reorder(blockId,direction,id = currentPageId.value) {
    if (![1,-1].includes(direction)) throw new Error('Недопустимое направление')
    const tree = clone(page(id).blocks)
    const at = editable(tree,blockId)
    const target = at.index + direction
    if (target < 0 || target >= at.siblings.length) return
    if (at.siblings[target].locked) throw new Error('Соседний блок заблокирован')
    return move(blockId,at.parentId,target,id)
  }
  function canTravel(direction,id = currentPageId.value) {
    revision.value
    if (!pages.value.some(item => item.id === id)) return false
    const h = ensure(id), index = h.index + direction
    return index >= 0 && index < h.entries.length
  }
  function travel(direction,id = currentPageId.value) {
    if (![1,-1].includes(direction) || !canTravel(direction,id)) return
    const h = ensure(id)
    h.group = undefined
    h.index += direction
    page(id).blocks = JSON.parse(h.entries[h.index])
    revision.value++
  }
  return { commit,insert,move,update,duplicate,remove,reorder,travel,
    canUndo:computed(() => canTravel(-1)),canRedo:computed(() => canTravel(1)) }
}
