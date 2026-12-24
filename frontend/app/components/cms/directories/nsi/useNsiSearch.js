import { ref, watch, onBeforeUnmount } from 'vue'
import { apiRequest } from '../../../../api/index.js'

export function useNsiSearch({ pageSize = 50, initialStatus = 'selectable', edition = ref('') } = {}) {
  const q = ref(''), status = ref(initialStatus), offset = ref(0)
  const items = ref([]), total = ref(0), nextOffset = ref(null), version = ref(null)
  const loading = ref(false), error = ref('')
  let timer, controller, sequence = 0

  async function load(at = offset.value) {
    clearTimeout(timer)
    controller?.abort()
    controller = new AbortController()
    const seq = ++sequence
    loading.value = true; error.value = ''; items.value = []; total.value = 0; nextOffset.value = null
    offset.value = at
    try {
      if(!edition.value){version.value=null;return}
      const params = new URLSearchParams({ version:edition.value, q: q.value.trim(), status: status.value,
        offset: String(at), limit: String(pageSize) })
      const data = await apiRequest(`/cms/nsi/medical-services/?${params}`, { signal: controller.signal })
      if (seq !== sequence) return
      items.value = data.items; total.value = data.total; nextOffset.value = data.next_offset
      version.value = data.dictionary_version
    } catch (e) {
      if (seq === sequence && e.name !== 'AbortError') error.value = e.message
    } finally { if (seq === sequence) loading.value = false }
  }
  watch([q, status, edition], () => {
    clearTimeout(timer); controller?.abort(); ++sequence
    items.value = []; nextOffset.value = null; total.value = 0; loading.value = true; offset.value = 0
    timer = setTimeout(() => load(0), 250)
  }, { flush: 'sync' })
  onBeforeUnmount(() => { clearTimeout(timer); controller?.abort(); ++sequence })
  return { q, status, offset, items, total, nextOffset, version, loading, error, load, pageSize }
}
