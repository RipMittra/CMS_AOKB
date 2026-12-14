// Extend the earlier isolated Vue loader for template-only components (Divider).
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { createRequire } from 'node:module'
import { load as loadBasic } from './basic-sfc-loader.mjs'
export { resolve } from './basic-sfc-loader.mjs'
const require = createRequire(import.meta.url)
const { parse, compileTemplate } = require('@vue/compiler-sfc')
export async function load(url, context, next) {
  if (url.endsWith('.vue')) {
    const filename=fileURLToPath(url)
    const { descriptor }=parse(readFileSync(filename,'utf8'),{filename})
    if (!descriptor.script && !descriptor.scriptSetup) {
      const result=compileTemplate({source:descriptor.template.content,filename,id:'isolated'})
      if (result.errors.length) throw new Error(result.errors.join('; '))
      return {format:'module',source:result.code+'\nexport default { render }\n',shortCircuit:true}
    }
  }
  return loadBasic(url,context,next)
}
