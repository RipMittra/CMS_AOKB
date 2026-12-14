import { getBlockContract } from './blocks/definitions.js'

// Optional additions to historical documents; no IDs are generated while reading.
export function validSectionFields(type, settings = {}) {
  if(!settings || typeof settings!=='object' || Array.isArray(settings))return false
  const contract = getBlockContract(type)
  if (contract?.validateSettings) return contract.validateSettings(settings)

  return true
}
