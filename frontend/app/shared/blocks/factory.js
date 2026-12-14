import { getBlockContract, getCoreBlockDefinition, createDefinedBlock } from './definitions.js'

export function createStructuralBlock(type, id) {
  const contract = getBlockContract(type)
  if (!contract?.acceptsChildren) throw new Error(`Unknown layout type: ${type}`)
  return { id, type, name: contract.title, schemaVersion: 1,
    settings: contract.createLayoutSettings(), children: contract.createChildren(id) }
}

// Same production semantics for both the new factory and the legacy adapter.
function assembleBlock(contract, id, settings, title) {
  const { type } = contract
  if (contract.acceptsChildren && type !== 'container') return createStructuralBlock(type, id)
  if (contract.createCompatibleSettings) return { id, type,
    name: contract.compatibleName?.(title) ?? contract.title, settings: contract.createDefaults() }
  if (!getCoreBlockDefinition(type)) return { id, type, name: title || 'Новый блок', settings }
  const block = createDefinedBlock(type, id)
  if (type !== 'container') block.settings = { ...block.settings, ...settings }
  if (title) block.name = title
  return block
}

/** Primary factory for new blocks. No persisted documents are rewritten. */
export function createBlockFromContract(type, id, options = {}) {
  const contract = getBlockContract(type)
  if (!contract) throw new Error(`Unknown block type: ${String(type)}`)
  if (typeof id !== 'string' || !id.trim()) throw new Error('Block id must be non-empty')
  const title = Object.hasOwn(options, 'title') ? options.title : contract.title
  const settings = contract.acceptsChildren || contract.createCompatibleSettings ? undefined : contract.createDefaults()
  return assembleBlock(contract, id, settings, title)
}

/** Historical callers may supply partial settings or even unknown types. */
export function createCompatibleBlock(type, id, legacySettings, title) {
  const contract = getBlockContract(type)
  if (!contract) return { id, type, name: title || 'Новый блок', settings: legacySettings }
  return assembleBlock(contract, id, legacySettings, title)
}
