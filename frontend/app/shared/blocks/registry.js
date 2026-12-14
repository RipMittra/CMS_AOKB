// Shared by the neutral contract, public renderers and editor bindings.
export function buildRegistry(bindings, { label = 'block registry', expectedKeys } = {}) {
  const result = Object.create(null)
  for (const binding of bindings) {
    const key = binding?.type
    if (typeof key !== 'string' || !key || ['__proto__', 'constructor', 'prototype', 'toString'].includes(key)) {
      throw new Error(`${label}: invalid key ${String(key)}`)
    }
    if (Object.hasOwn(result, key)) throw new Error(`${label}: duplicate key ${key}`)
    result[key] = binding
  }
  if (expectedKeys) {
    const expected = new Set(expectedKeys)
    const missing = [...expected].filter(key => !Object.hasOwn(result, key))
    const unexpected = Object.keys(result).filter(key => !expected.has(key))
    if (missing.length || unexpected.length) {
      throw new Error(`${label}: missing [${missing.join(', ')}]; unexpected [${unexpected.join(', ')}]`)
    }
  }
  return Object.freeze(result)
}
