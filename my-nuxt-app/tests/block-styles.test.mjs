import test from 'node:test'
import assert from 'node:assert/strict'
import { VIEWPORTS, deviceForWidth, effectiveSettings, gridLayoutForDevice, dimension, extraStyles } from '../app/shared/blockStyles.js'

test('preview sizes resolve to matching devices', () => {
  for (const [device, width] of Object.entries(VIEWPORTS)) assert.equal(deviceForWidth(width), device)
})
test('device overrides fall back independently without mutating persisted settings', () => {
  const settings = { fontSize:32, width:'100%', layout:{ columns:2, gap:16 }, responsive:{ mobile:{ fontSize:24, layout:{ gap:8 } } } }
  const before = JSON.stringify(settings)
  assert.equal(effectiveSettings(settings, 'tablet').fontSize, 32)
  const mobile = effectiveSettings(settings, 'mobile')
  assert.equal(mobile.width, '100%')
  assert.equal(mobile.fontSize, 24)
  assert.deepEqual(mobile.layout, { columns:2, gap:8 })
  assert.equal(JSON.stringify(settings), before)
})
test('dimensions reject arbitrary CSS and retain zero and percentages', () => {
  assert.equal(dimension(0), '0px')
  assert.equal(dimension('75%'), '75%')
  for (const value of ['url(x)', '1px; color:red', '-5px', Infinity, {}]) assert.equal(dimension(value), undefined)
  assert.equal(extraStyles({ width:'50%', borderStyle:'solid', shadow:'soft' }).width, '50%')
  assert.equal(extraStyles({ shadow:'url(x)', borderStyle:'invalid' }).boxShadow, undefined)
})
test('legacy device layout values override the base layout with canonical values winning locally', () => {
  const settings = {
    layout: { columns: 3, gap: 16 },
    responsive: { mobile: { columns: 1, gap: 0 }, tablet: { columns: 1, layout: { columns: 2 } } },
  }
  assert.deepEqual(effectiveSettings(settings, 'mobile').layout, { columns: 1, gap: 0 })
  assert.deepEqual(effectiveSettings(settings, 'tablet').layout, { columns: 2, gap: 16 })
  assert.deepEqual(effectiveSettings({ layout: 'flex', columns: 3 }).layout, { mode: 'flex', columns: 3 })
})

test('grid uses layout defaults and keeps existing explicit spacing', () => {
  assert.deepEqual(gridLayoutForDevice('container'), { columns: 2, narrowColumns: 1, gap: 24 })
  assert.deepEqual(gridLayoutForDevice('section'), { columns: 1, narrowColumns: 1, gap: 24 })
  assert.equal(gridLayoutForDevice('container', { layout: { gap: 16 } }).gap, 16)
})

test('device grid honors explicit columns and zero gap, then falls back on reset', () => {
  const base = { layout: { columns: 3, gap: 16 } }
  const settings = { ...base, responsive: { tablet: { columns: 2 }, mobile: { columns: 2, layout: { columns: 3, gap: 0 } } } }
  assert.deepEqual(gridLayoutForDevice('container', settings, 'tablet'), { columns: 2, narrowColumns: 2, gap: 16 })
  assert.deepEqual(gridLayoutForDevice('container', settings, 'mobile'), { columns: 3, narrowColumns: 3, gap: 0 })
  assert.deepEqual(gridLayoutForDevice('container', base, 'mobile'), { columns: 1, narrowColumns: 1, gap: 16 })
})
