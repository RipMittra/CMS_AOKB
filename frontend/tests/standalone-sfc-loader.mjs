import { load as loadDomain } from './domain-sfc-loader.mjs'
export { resolve } from './domain-sfc-loader.mjs'
export async function load(url,context,next) {
  const result=await loadDomain(url,context,next)
  // Nuxt automatically imports useId in the real application.
  if(url.endsWith('/StatisticLifeLine.vue')) return {...result,source:"import { useId } from 'vue'\n"+result.source}
  return result
}
