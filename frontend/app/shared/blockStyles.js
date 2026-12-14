import { getLayoutDefinition } from './blocks/layouts.js'

export const VIEWPORTS = Object.freeze({ desktop: 1440, tablet: 768, mobile: 375 })
export function deviceForWidth(width) { return width <= 520 ? 'mobile' : width <= 1024 ? 'tablet' : 'desktop' }
export function readLayout(layout) {
  if (layout === 'grid' || layout === 'flex') return { mode: layout }
  return layout ?? {}
}
export function effectiveSettings(settings = {}, device = 'desktop') {
  const override = settings.responsive?.[device] ?? {}
  const result = { ...settings, ...override }
  result.layout = { ...readLayout(settings.layout), ...readLayout(override.layout) }
  for (const key of ['columns', 'gap']) {
    const value = override.layout?.[key] ?? override[key] ?? settings.layout?.[key] ?? settings[key]
    if (value !== undefined) result.layout[key] = value
  }
  return result
}
export function gridLayoutForDevice(blockType, settings = {}, device = 'base') {
  const layout = effectiveSettings(settings, device).layout
  const override = device === 'base' ? undefined : settings.responsive?.[device]
  const overrideColumns = override?.layout?.columns ?? override?.columns
  const clampColumns = value => Math.min(4, Math.max(1, Math.round(Number(value)) || 1))
  const columns = clampColumns(layout.columns ?? getLayoutDefinition(blockType)?.columns ?? 2)
  const narrowColumns = clampColumns(overrideColumns ?? 1)

  return {
    columns: device === 'mobile' ? narrowColumns : columns,
    narrowColumns,
    gap: Math.min(96, Math.max(0, Number(layout.gap ?? 24) || 0)),
  }
}

export function dimension(value) {
  if (typeof value === 'number' && Number.isFinite(value) && value >= 0) return `${value}px`
  if (typeof value === 'string' && /^(auto|(?:\d+(?:\.\d+)?)(?:px|%|rem|vh|vw))$/.test(value)) return value
  return undefined
}
export function extraStyles(s) {
  const result = { boxSizing: 'border-box' }
  for (const key of ['width', 'minWidth', 'maxWidth', 'height', 'minHeight', 'maxHeight']) result[key] = dimension(s[key])
  if (Number.isFinite(s.borderWidth)) result.borderWidth = `${Math.max(0, s.borderWidth)}px`
  if (['none','solid','dashed','dotted'].includes(s.borderStyle)) result.borderStyle = s.borderStyle
  if (/^#[0-9a-f]{6}$/i.test(s.borderColor)) result.borderColor = s.borderColor
  result.boxShadow = { none: 'none', soft: '0 4px 16px #0002', strong: '0 8px 28px #0003' }[s.shadow]
  result.textAlign = ['left','center','right','justify'].includes(s.align) ? s.align : undefined
  return result
}
