// Match Python len(str): Unicode code points, not UTF-16 code units.
// Fast path avoids allocating another copy of large rich-text fields.
export function boundedString(value, max) {
  if (typeof value !== 'string') return false
  if (value.length <= max) return true
  if (value.length > 2 * max) return false
  let length = 0
  for (const _ of value) if (++length > max) return false
  return true
}

export function optionalBoundedString(row, key, max) {
  return !(key in row) || boundedString(row[key], max)
}
