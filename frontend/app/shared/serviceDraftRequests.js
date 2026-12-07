// Keep the exact operation across an uncertain response; never retry with a new UUID.
export function serviceDraftRequest(id,revision,draft,createId=()=>crypto.randomUUID()) {
  const copy=JSON.parse(JSON.stringify(draft))
  if(typeof copy.title!=='string' || !copy.title.trim())throw new Error('Укажите название услуги.')
  if(id && !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id))throw new Error('Некорректная запись услуги.')
  if(id && (!Number.isSafeInteger(revision)||revision<1))throw new Error('Сначала получите актуальный черновик.')
  return id ? {endpoint:`/cms/services/${id}/`,method:'PATCH',body:{operation_id:createId(),expected_revision:revision,changes:copy}}
    : {endpoint:'/cms/services/',method:'POST',body:{operation_id:createId(),client_id:createId(),draft:copy}}
}
