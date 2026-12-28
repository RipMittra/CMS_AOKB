// The production SSR network deliberately has no access to the user's CMS session.
// Preview components stay inside ClientOnly until the browser has checked the role.
export default defineNuxtRouteMiddleware(async (to) => {
  if (import.meta.server) return
  const allowed = to.path.replace(/\/$/, '') === '/employee-preview'
    ? ['Editor', 'Administrator'] : ['Author', 'Editor', 'Administrator']
  try {
    const me = await $fetch<{role?: string}>('/api/auth/me/', {
      credentials: 'same-origin', cache: 'no-store', retry: 0, timeout: 5000,
    })
    if (me.role && allowed.includes(me.role)) return
  } catch {
    // No session or no reliable confirmation of access.
  }
  return navigateTo('/builder', { replace: true })
})
