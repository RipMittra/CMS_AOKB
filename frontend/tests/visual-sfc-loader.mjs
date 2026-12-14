// Nuxt normally auto-imports these two Vue functions for HomeDemoBanner.
import { load as loadUtility } from './utility-sfc-loader.mjs'
export { resolve } from './utility-sfc-loader.mjs'
export async function load(url,context,next) {
  const result=await loadUtility(url,context,next)
  if(url.endsWith('/HomeDemoBanner.vue')) return {...result,source:"import { computed, useId } from 'vue'\n"+result.source}
  if(url.endsWith("/ColorPicker.vue")) return {...result,source:"import { computed } from 'vue'\n"+result.source}
  return result
}
