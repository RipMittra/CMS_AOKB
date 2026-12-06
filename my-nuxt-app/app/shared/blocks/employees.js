// Links and photographs share the same safe HTTP/local address policy.
export function employeeUrl(value) {
  if (typeof value !== 'string') return undefined
  const url = value.trim()
  if (!url || /[\u0000-\u0020\u007f\\]/.test(url)) return undefined
  if (/^\/(?!\/)/.test(url)) return url
  if (!/^https?:\/\//i.test(url)) return undefined
  try {
    const parsed = new URL(url)
    return parsed.hostname && !parsed.username && !parsed.password ? url : undefined
  } catch { return undefined }
}
