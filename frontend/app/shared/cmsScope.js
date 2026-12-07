export function cmsScope() {
  if (typeof localStorage === 'undefined') return ''
  try {
    const id = localStorage.getItem('aokb-cms-user')
    return /^\d+$/.test(id ?? '') ? `-user-${id}` : ''
  } catch { return '' }
}
