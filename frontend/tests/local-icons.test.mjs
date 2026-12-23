import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
const root = new URL('../', import.meta.url)
const config = readFileSync(new URL('nuxt.config.ts', root), 'utf8')
const pkg = JSON.parse(readFileSync(new URL('package.json', root), 'utf8'))
test('icon provider uses local collections without public API fallback', () => {
  assert.match(config, /provider: 'server'/)
  assert.match(config, /fallbackToApi: false/)
  assert.match(config, /collections: \['tabler', 'lucide'\]/)
  for (const name of ['tabler', 'lucide']) assert.ok(pkg.dependencies[`@iconify-json/${name}`])
})
test('all explicit application icon names are in the client bundle', () => {
  const dir = new URL('app/', root)
  for (const entry of readdirSync(dir, { recursive: true, withFileTypes: true })) {
    if (!entry.isFile() || !/\.(vue|js|ts|css|json)$/.test(entry.name)) continue
    const source = readFileSync(join(entry.parentPath, entry.name), 'utf8')
    for (const [, collection, name] of source.matchAll(/(?:i-)?(tabler|lucide)[:-]([a-z0-9-]+)/g)) {
      assert.ok(config.includes(`'${collection}:${name}'`), `${entry.name}: ${collection}:${name}`)
    }
  }
})
