import { catalogKeys, compactQuery, publicId, tabKey } from './publicUrls.js'
import { resolveContentPanel, tabQueryKey } from './contentNavigation.js'
import { catalogEntries, catalogDetails, catalogContent } from './blocks/navigationCatalog.js'

// Only a selected record extends the trail. Ordinary tabs and default rows do not.
function selectedRecord(blocks, query) {
  for (const block of blocks ?? []) {
    if (block.hidden) continue
    if (block.type === 'catalog') {
      const keys = catalogKeys(block.id)
      const rows = catalogEntries(block)
      const chosen = rows.find(row => publicId(row.id) === query[keys.entry])
      const entry = chosen ?? rows[0]
      const detail = catalogDetails(entry).find(row => publicId(row.id) === query[keys.detail])
      if (chosen || detail) return { keys, entry, detail }
      continue
    }
    const children = block.type === 'tabs'
      ? resolveContentPanel(block.children, query[tabKey(block.id)] ?? query[tabQueryKey(block.id)], '')?.children
      : block.children
    const match = selectedRecord(children, query)
    if (match) return match
  }
}

// The URL carries only public record keys. Resolve labels and membership from
// the published directory, including when a profile opens in a new tab.
export function employeeOrigin(query) {
  const key = query.center !== undefined ? 'center' : 'unit'
  const entry = query[key]
  const detail = query[key + '-detail']
  const valid = value => typeof value === 'string' && /^(?:[a-z0-9][a-z0-9-]{0,23}|~[a-f0-9]{16})$/.test(value)
  if ((query.center !== undefined && query.unit !== undefined) || !valid(entry) ||
      (detail !== undefined && !valid(detail))) return null
  const services = key === 'unit'
  return {
    path: services ? '/services/' : '/centers/',
    key, entry, detail,
    base: services ? { tab: 'departments' } : {},
  }
}

export function employeeParents(page, blocks, origin, id) {
  if (!origin || page.path !== origin.path || !id) return []
  const { path, base, key, entry, detail } = origin
  const entryQuery = { ...base, [key]: entry }
  const record = selectedRecord(blocks, { ...entryQuery, [key + '-detail']: detail })
  if (!record || record.keys.entry !== key || publicId(record.entry.id) !== entry ||
      (detail && !record.detail)) return []
  const containsEmployee = rows => rows.some(row => row.type === 'employees'
    ? row.settings?.items?.some(item => String(item.employeeId) === id ||
        item.id === 'profile-' + id || item.linkUrl === '/employee/?id=' + id)
    : containsEmployee(catalogContent(row)))
  if (!containsEmployee(catalogContent(record.detail ?? record.entry))) return []

  const title = row => row.settings?.title || row.name
  const parents = [{ title: 'Главная', path: '/' }, { title: page.title, path }]
  if (key === 'unit') parents.push({ title: 'Подразделения', path: { path, query: base } })
  parents.push({ title: title(record.entry), path: { path, query: entryQuery } })
  if (record.detail) parents.push({
    title: title(record.detail),
    path: { path, query: { ...entryQuery, [key + '-tab']: 'items', [key + '-detail']: detail } },
  })
  return parents
}

// Only carry list controls to an existing published parent, never a caller-supplied URL.
export function employeeListQuery(query) {
  return listQuery(query, ['q', 'department', 'offset'])
}

function listQuery(query, keys) {
  return Object.fromEntries(keys
    .filter(key => typeof query[key] === 'string' && query[key] && !(key.endsWith('offset') && query[key] === '0'))
    .map(key => [key, query[key]]))
}

function listParent(items, path, filters) {
  const index = items.findIndex(item => item.path === path)
  if (index < 0 || index === items.length - 1) return
  if (Object.keys(filters).length) items[index] = { ...items[index], path: { path, query: filters } }
}

export function pageBreadcrumbs(page, blocks, routeQuery, employeeName) {
  if (!page || ['/', '/for-patients/'].includes(page.path)) return []
  const items = page.breadcrumbs?.slice() ?? [
    { title: 'Главная', path: '/' }, { title: page.title, path: page.path },
  ]
  if (page.path === '/employee/' || page.path.startsWith('/specialists/')) {
    listParent(items, '/specialists/', employeeListQuery(routeQuery))
  }
  if (page.path.startsWith('/services/')) {
    listParent(items, '/services/', listQuery(routeQuery,
      ['service_q', 'service_category', 'service_location', 'service_conditions', 'service_offset']))
  }
  if (page.path === '/employee/') {
    items[items.length - 1] = { title: employeeName || 'Профиль сотрудника' }
    return items
  }
  const query = compactQuery(routeQuery)
  const record = selectedRecord(blocks, query)
  if (!record) return items
  const { entry, detail, keys } = record
  const title = row => row.settings?.title || row.name || 'Без названия'
  delete query[keys.detail]
  delete query[keys.tab]
  delete query[keys.entry]
  items[items.length - 1] = { title: page.title, path: { path: page.path, query } }
  const entryQuery = { ...query, [keys.entry]: publicId(entry.id) }
  items.push({ title: title(entry), path: { path: page.path, query: entryQuery } })
  if (detail) items.push({ title: title(detail) })
  return items
}
