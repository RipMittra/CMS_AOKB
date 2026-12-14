import { getCoreBlockDefinition } from './definitions.js'
export { createCompatibleBlock, createBlockFromContract } from './factory.js'

/** Stable public block metadata, independent of Vue and the renderer. */
export function getCoreMetadata(type) {
  const definition = getCoreBlockDefinition(type)
  if (!definition) return null
  return {
    title: definition.title,
    category: definition.category,
    acceptsChildren: definition.acceptsChildren,
    fields: definition.fields,
    schemaVersion: 1,
  }
}
