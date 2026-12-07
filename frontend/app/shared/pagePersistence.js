// Only persisted document fields participate in dirty detection. UI state and
// server metadata never affect this fingerprint. Stored in local drafts only.
export function documentFingerprint(page) {
  return JSON.stringify({ title: page.title, slug: page.slug || page.id, blocks: page.blocks })
}

export function mergeRemotePages(localPages, remotePages) {
  const remaining = [...remotePages]
  const merged = localPages.map(local => {
    const index = remaining.findIndex(remote =>
      (local.backendId != null && remote.backendStore === local.backendStore && remote.backendId === local.backendId) ||
      (remote.slug === (local.slug || local.id)),
    )
    if (index < 0) return local
    const [remote] = remaining.splice(index, 1)
    // Legacy drafts have no baseline: preserve them rather than guessing that
    // their content is disposable. Attach server identity to avoid duplicate POSTs.
    if (!local.syncedFingerprint || documentFingerprint(local) !== local.syncedFingerprint) {
      return { ...local, backendId: remote.backendId, backendStore: remote.backendStore, slug: remote.slug }
    }
    return { ...remote, id: local.id }
  })
  return [...merged, ...remaining]
}
