// The production Nuxt auto-import layer is not present in isolated SSR tests.
import { load as loadVisual, resolve as resolveVisual } from './visual-sfc-loader.mjs'
export async function resolve(specifier, context, next) {
  if (specifier === '#components') return { url: new URL('./domain-nuxt-components.mjs', import.meta.url).href, shortCircuit: true }
  return resolveVisual(specifier, context, next)
}
export async function load(url, context, next) {
  const result=await loadVisual(url,context,next)
  const additions={
    'ContactDirectory.vue': 'ref, useId, inject, computed, watch, nextTick, onBeforeUnmount',
    'ContactSettings.vue': 'computed, ref, onMounted',
    'ContactMap.vue': 'computed, useId',
    'ServiceCatalog.vue': 'ref, inject, computed, watch',
    'ServiceCatalogSettings.vue': 'inject',
    'EmployeesSettings.vue': 'ref',
    'EmployeeSelectedProfile.vue': 'computed, ref, watch, onMounted',
    'RecursiveBlockNode.vue': 'provide, computed',
  }
  const name=url.split('/').at(-1)
  return additions[name] ? {...result,source:`import { ${additions[name]} } from 'vue'\n`+result.source} : result
}
