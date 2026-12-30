import { readdirSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { parse } from 'vue/compiler-sfc'
import postcss from 'postcss'

const root = new URL('../app/', import.meta.url)
const shared = 'assets/css/styles/typography.css'
const property = /^(?:font(?:-.+)?|color|line-height|letter-spacing|text-decoration.*|list-style.*|margin.*|padding.*|--(?:text-gap|heading-gap|link-color|link-hover))$/i
const target = /\.(?:rich-text(?:-content|-editor)?|custom-heading|text-block-title|ProseMirror|tiptap)(?![\w-])|\[contenteditable\b/
const tag = /(?:^|[\s(,>])(?:h[1-4]|strong|b|p|ol|ul|li|blockquote|mark|a)(?=$|[\s:,)>{])/i
const guard = ':not(:where(.rich-text-editor *, .rich-text-content *))'
let count = 0
const errors = []

function conflict(selector, prop, file, mobile) {
  if (!property.test(prop)) return false
  const s = selector.replaceAll(guard, '')
    .replace(/:not\((?:\:where\()?\.custom-heading, \.text-block-title, \.rich-text-content \*\)\)?/g, '')
    .replaceAll(':not(.rich-text-content *)', '')
  if (s.includes('.accessible-mode')) return false
  if (file.endsWith('/patients.css') && mobile &&
      /h[12]\.custom-heading/.test(s) && /^(font-size|line-height)$/.test(prop)) return false
  if (s === '.text-block--accent .rich-text' && prop === 'color') return false
  if (/^\.settings-text-editor :deep\(\[contenteditable="true"\]\)$/.test(s) && prop === 'padding') return false
  if (target.test(s)) return true
  if (selector.includes(guard) || selector.includes('.rich-text-content *)')) return false
  // Direct children of interface containers cannot be inside the text editor.
  if (/>\s*(?:h[1-4]|p|header h2)\)?$/.test(s) || s.endsWith('.navigation-editor > .top h1)')) return false
  return tag.test(s) && (s.includes(':deep(') || /\.cms-content\b/.test(s) ||
    /^\.preview-page\s+(?![.\[])/.test(s))
}

function scan(css, file, offset) {
  postcss.parse(css, { from: file }).walkDecls(decl => {
    if (!property.test(decl.prop)) return
    let selectors = ['']
    let mobile = false
    for (let node = decl.parent; node; node = node.parent) {
      if (node.type === 'rule') {
        selectors = node.selectors.flatMap(parent => selectors.map(child =>
          child.includes('&') ? child.replaceAll('&', parent) : (parent + ' ' + child).trim()))
      }
      if (node.type === 'atrule' && node.name === 'media' && node.params === '(max-width: 600px)')
        mobile = true
    }
    for (const s of selectors) {
      if (conflict(s, decl.prop, file, mobile))
        errors.push(file + ':' + (offset + decl.source.start.line) + ' ' + s + ' → ' + decl.prop)
    }
  })
}

// Regression examples exercise the same selector expansion as project files.
for (const example of [
  '.catalog :deep(.rich-text strong) { color: var(--unit-label) }',
  '.cms-content > section :deep(p) { line-height: 1.45 }',
  '.cms-content :is(h1,h2,h3) { font-weight: 700 }',
  '.card { & .rich-text-content { & h3 { font-size: 15px } } }',
]) {
  scan(example, 'example.css', 0)
  if (!errors.length) throw new Error('Не обнаружено переопределение: ' + example)
  errors.length = 0
}

for (const name of readdirSync(root, { recursive: true })) {
  const file = name.replaceAll('\\', '/')
  if (!/\.(css|vue)$/.test(file) || file === shared) continue
  const filename = fileURLToPath(new URL(file, root))
  const source = readFileSync(filename, 'utf8')
  if (file.endsWith('.css')) scan(source, file, 0)
  else {
    const result = parse(source, { filename })
    if (result.errors.length) throw result.errors[0]
    for (const style of result.descriptor.styles) scan(style.content, file, style.loc.start.line - 1)
  }
  count++
}
const sheet = postcss.parse(readFileSync(new URL(shared, root), 'utf8'))
let inheritedBold = false
sheet.walkRules(rule => {
  if (rule.selector.includes(':is(strong, b)') && rule.parent.selector?.includes('.rich-text-editor') &&
      rule.parent.selector.includes('.rich-text-content') &&
      rule.some(d => d.prop === 'color' && d.value === 'inherit') &&
      rule.some(d => d.prop === 'font-weight' && d.value === '650')) inheritedBold = true
})
if (!inheritedBold) errors.push(shared + ' — проверьте цвет и насыщенность жирного текста')
if (!readFileSync(new URL('../nuxt.config.ts', import.meta.url), 'utf8').includes(shared))
  errors.push('nuxt.config.ts — не подключена общая типографика')
console.log('Проверено файлов:', count, 'Конфликтов:', errors.length)
if (errors.length) {
  console.error(errors.join('\n'))
  process.exitCode = 1
}
