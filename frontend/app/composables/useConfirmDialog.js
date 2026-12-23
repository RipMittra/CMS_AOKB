import { useState } from '#app'
export function useConfirmDialog() {
  const request = useState('cms-confirm-request', () => null)
  // One pending confirmation per application; concurrent requests fail closed.
  function ask(message) {
    if (!import.meta.client || request.value) return Promise.resolve(false)
    return new Promise(resolve => {
      const finish = event => { request.value = null; resolve(event.detail === true) }
      window.addEventListener('cms-confirm-result', finish, { once:true })
      request.value = String(message)
    })
  }
  return { request, ask }
}
