// A parent containing a locked descendant cannot be removed as a group.
export function selectableBlocks(tree) {
  const result = []
  const hasLock = node => node.locked || (node.children ?? []).some(hasLock)
  function visit(nodes, locked = false) {
    for (const node of nodes) {
      if (!locked && !hasLock(node)) result.push(node.id)
      visit(node.children ?? [], locked || node.locked)
    }
  }
  visit(tree)
  return result
}
export function toggleSubtree(tree, ids, id) {
  const allowed = new Set(selectableBlocks(tree))
  const selected = new Set(ids)
  function visit(nodes) {
    for (const node of nodes) {
      if (node.id === id) {
        if (!allowed.has(id)) return true
        const add = !selected.has(id)
        function apply(n) {
          if (add) selected.add(n.id); else selected.delete(n.id)
          for (const child of n.children ?? []) apply(child)
        }
        apply(node)
        return true
      }
      if (visit(node.children ?? [])) {
        if (selected.has(node.id) && !(node.children ?? []).every(n => selected.has(n.id))) selected.delete(node.id)
        return true
      }
    }
    return false
  }
  visit(tree)
  return [...selected].filter(id => allowed.has(id))
}
export function removeSelectedBlocks(tree, ids) {
  const allowed = new Set(selectableBlocks(tree))
  const selected = new Set(ids)
  if ([...selected].some(id => !allowed.has(id))) throw new Error('Выбранный блок отсутствует или заблокирован')
  function prune(nodes) {
    return nodes.filter(n => !selected.has(n.id)).map(n => n.children ? {...n, children: prune(n.children)} : n)
  }
  return prune(tree)
}
