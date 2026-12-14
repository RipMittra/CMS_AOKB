import { load as loadStandalone } from './standalone-sfc-loader.mjs'
export { resolve } from './standalone-sfc-loader.mjs'
export async function load(url,context,next) {
  if(url.endsWith('.css'))return {format:'module',source:'export default {}',shortCircuit:true}
  const result=await loadStandalone(url,context,next)
  if(url.endsWith('/ContentTabs.vue'))return {...result,source:"import { inject, useId, ref, computed, watch } from 'vue'\n"+result.source}
  return result
}
