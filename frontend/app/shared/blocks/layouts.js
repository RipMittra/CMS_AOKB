import { BLOCK_TYPES, getBlockContract } from './definitions.js'
import { createStructuralBlock } from './factory.js'

export const BASIC_TYPES = ['heading','text','image','list','button','divider','table','documents']
// Layout iteration order is observable in older consumers; preserve it.
const structuralTypes = BLOCK_TYPES.filter(type => getBlockContract(type).acceptsChildren)
const layoutOrder = [...structuralTypes.filter(type => getBlockContract(type).catalogRole), ...structuralTypes.filter(type => !getBlockContract(type).catalogRole)]
export const LAYOUTS = Object.fromEntries(layoutOrder.map(type => {
  const { title, columns } = getBlockContract(type)
  return [type, { title, columns }]
}))
export function getLayoutDefinition(type) {
  return typeof type === 'string' && Object.hasOwn(LAYOUTS, type) ? LAYOUTS[type] : null
}
export function allowedChildren(type) {
  return getBlockContract(type)?.allowedChildren?.(BASIC_TYPES, Object.keys(LAYOUTS)) ?? []
}
export function createLayout(type,id) {
  return createStructuralBlock(type,id)
}
export { validTable } from './utility.js'
