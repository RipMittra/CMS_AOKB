export function useSettingsCollection(read, write, create, { minimum = 0 } = {}) {
  return {
    update(index, key, value, group) {
      const items = [...read()]
      if (!items[index]) return
      items[index] = { ...items[index], [key]: value }
      write(items, group)
    },
    add() {
      write([...read(), create()])
    },
    remove(index) {
      const items = [...read()]
      if (items.length <= minimum || !items[index]) return
      items.splice(index, 1)
      write(items)
    },
    move(index, direction) {
      const items = [...read()]
      const target = index + direction
      if (!items[index] || !items[target] || Math.abs(direction) !== 1) return
      const [item] = items.splice(index, 1)
      items.splice(target, 0, item)
      write(items.map(entry => entry.id != null ? entry : {
        ...entry,
        id: globalThis.crypto?.randomUUID?.() ?? `item-${Date.now()}-${Math.random().toString(36).slice(2)}`,
      }))
    },
  }
}
