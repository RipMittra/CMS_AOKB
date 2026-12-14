import { ref } from 'vue'
import * as pagesApi from '../api/pages.js'
import { apiRequest } from '../api/index.js'
import { writeDocument, toEditorBlocks } from '../shared/pageDocument.js'

function ordered(value) {
  if (Array.isArray(value)) return value.map(ordered)
  if (value && typeof value === 'object') return Object.fromEntries(Object.keys(value).sort().map(key => [key,ordered(value[key])]))
  return value
}
export function cmsFingerprint(page) {
  return JSON.stringify(ordered({ title: page.title, slug: page.slug || page.id, parent: page.parent ?? null,
    seo_title: page.seoTitle || '', seo_description: page.seoDescription || '', content: writeDocument(page.blocks) }))
}
function draft(page) { return JSON.parse(cmsFingerprint(page)) }
function mapped(data) {
  return { id:`cms-${data.id}`, backendId:data.id, backendStore:'cms-v1', clientId:data.client_id,
    title:data.draft.title, slug:data.draft.slug, parent:data.draft.parent, draftPath:data.draft.draft_path, seoTitle:data.draft.seo_title,
    seoDescription:data.draft.seo_description, blocks:toEditorBlocks(data.draft.content),
    draftRevision:data.draft_revision, publication:data.publication, permissions:data.permissions, serverStatus:data.status,site:data.site }
}
export function createCmsBackend({ pages, currentPageId, flushLocal }, api = pagesApi) {
  const workspaceUser = typeof localStorage === 'undefined' ? null : localStorage.getItem('aokb-cms-user')
  const saveStates = ref({}), loadError = ref('')
  const inFlight = new Map()
  const find = id => pages.value.find(p => p.id === id)
  const state = (id,status,error='',operation='') => { saveStates.value[id] = {status,error,operation} }
  const durable = async () => { if (await flushLocal() !== true) throw new Error('Не удалось записать запрос локально. Серверный запрос не отправлен.') }
  function run(id, fn) {
    if (inFlight.has(id)) return inFlight.get(id)
    const promise = fn().finally(() => inFlight.delete(id))
    inFlight.set(id,promise)
    return promise
  }
  async function loadPagesFromBackend() {
    try {
      const remote = (await api.getPages()).map(data => {
        const page = mapped(data); page.cmsBaseline = cmsFingerprint(page); return page
      })
      const remaining = [...remote]
      pages.value = pages.value.map(local => {
        const i = remaining.findIndex(r => (local.backendStore === 'cms-v1' && local.backendId === r.backendId) || (local.clientId && local.clientId === r.clientId))
        if (i<0) {
          // Remove clean cached copies of server-deleted pages. Preserve local
          // edits and pending operations for explicit recovery/export.
          if (local.backendStore === 'cms-v1' && !local.cmsPending && local.cmsBaseline && cmsFingerprint(local) === local.cmsBaseline) return null
          return local
        }
        const server = remaining.splice(i,1)[0]
        if (local.cmsPending) return {...local,draftPath:server.draftPath}
        if (cmsFingerprint(local) !== local.cmsBaseline) return {
          ...local,draftPath:server.draftPath,
          ...(server.draftRevision !== local.draftRevision ? {cmsConflict:true} : {}),
        }
        return {...server,id:local.id}
      }).filter(Boolean).concat(remaining)
      if (!find(currentPageId.value)) currentPageId.value = pages.value[0]?.id
      loadError.value = ''
      // Explicit recovery of exact stored operations; no speculative rebase of drafts.
      for (const page of pages.value) if (page.cmsPending) await run(page.id,() => perform(page.id))
      return true
    } catch (error) { loadError.value = error.message; return false }
  }
  async function perform(id, action='save', reviewed=null) {
    const page = find(id)
    if (!page) throw new Error('Страница не найдена')
    let sent = false
    try {
      const session = await (api.getSession ? api.getSession() : apiRequest('/auth/me/'))
      const owner = String(session.id)
      if (workspaceUser && workspaceUser !== owner) throw new Error('Учётная запись изменилась. Перезагрузите редактор.')
      const pending = page.cmsPending
      if (pending && pending.owner !== owner) throw new Error('Запрос принадлежит другой учётной записи.')
      if (pending && Date.now()-pending.createdAt >= 30*86400000) throw new Error('Срок повтора истёк. Сравните серверную версию перед новым сохранением.')
      if (!pending) {
        const modern = page.backendStore === 'cms-v1' && page.backendId
        if (action !== 'save' && !modern) throw new Error('Сначала сохраните страницу на сервере.')
        page.clientId ||= crypto.randomUUID()
        const data = draft(page)
        const payload = action === 'save'
          ? modern ? {operation_id:crypto.randomUUID(),expected_revision:page.draftRevision,changes:data}
            : {operation_id:crypto.randomUUID(),client_id:page.clientId,...data}
          : {operation_id:crypto.randomUUID(),expected_publication_version:reviewed?.publication.version ?? page.publication?.version ?? 0,
            ...(action === 'publish' ? {expected_revision:reviewed?.draft_revision ?? page.draftRevision} : {})}
        if (action === 'setHome') {
          payload.expected_revision=page.draftRevision
          payload.expected_structure_version=page.site.structure_version
          const previous=(await api.getPages()).find(p=>p.site.home_page_id===p.id && p.id!==page.backendId)
          if (previous) {
            payload.previous_home_path=`/${previous.draft.slug}/`
            payload.expected_previous_publication_version=previous.publication.version
          }
        }
        page.cmsPending = {owner,action:action === 'save' ? (modern ? 'update' : 'create') : action,
          backendId:modern || null,payload,fingerprint:reviewed ? cmsFingerprint(mapped(reviewed)) : cmsFingerprint(page),createdAt:Date.now()}
      }
      await durable()
      const request = JSON.parse(JSON.stringify(page.cmsPending))
      state(id,'saving')
      sent = true
      let result
      if (request.action === 'create') result = await api.createPage(request.payload)
      if (request.action === 'update') result = await api.updatePage(request.backendId,request.payload)
      if (request.action === 'publish') result = await api.publishPage(request.backendId,request.payload)
      if (request.action === 'unpublish') result = await api.unpublishPage(request.backendId,request.payload)
      if (request.action === 'setHome') result = await api.setHomePage(request.backendId,request.payload)
      if (!result?.draft || !Number.isInteger(result.id) || !Number.isInteger(result.draft_revision)) throw new Error('Некорректное подтверждение сервера; результат запроса неизвестен.')
      const target = find(id)
      if (!target) throw new Error('Локальная страница недоступна.')
      const normalized = mapped(result)
      if (cmsFingerprint(target) === request.fingerprint) Object.assign(target,normalized,{id})
      else Object.assign(target,{backendId:result.id,backendStore:'cms-v1',clientId:result.client_id,
        draftRevision:result.draft_revision,publication:result.publication,permissions:result.permissions,serverStatus:result.status,site:result.site})
      if (['create','update'].includes(request.action)) target.cmsBaseline = cmsFingerprint(normalized)
      delete target.cmsPending
      await flushLocal()
      state(id,cmsFingerprint(target) === target.cmsBaseline ? 'saved' : 'pending')
      return result
    } catch (error) {
      const failedAction = page.cmsPending?.action || action
      if (sent && error.status && error.status < 500 && ![401,403].includes(error.status) && error.code !== 'operation_in_progress') {
        delete page.cmsPending
        await flushLocal()
      }
      if (error.code === 'revision_conflict') page.cmsConflict = true
      state(id,error.code === 'revision_conflict' ? 'conflict' : sent && (!error.status || error.status >= 500) ? 'verifying' : 'error',error.message,failedAction)
      throw error
    }
  }
  function savePageToBackend(id) {
    if (['publish','unpublish','setHome'].includes(find(id)?.cmsPending?.action)) {
      return Promise.reject(new Error('Результат предыдущей операции публикации ещё не установлен. Проверьте её результат отдельно; сохранение черновика не повторяет публикацию.'))
    }
    return run(id,async () => {
      if (find(id)?.cmsConflict) throw new Error('Сначала сравните и разрешите конфликт версий.')
      return perform(id)
    })
  }
  function publishPageInBackend(id) {
    return run(id,async () => {
      if (find(id)?.cmsConflict) throw new Error('Сначала разрешите конфликт версий.')
      if (['publish','unpublish','setHome'].includes(find(id)?.cmsPending?.action)) return perform(id)
      await perform(id)
      if (cmsFingerprint(find(id)) !== find(id).cmsBaseline) throw new Error('Во время сохранения появились новые правки. Сохраните их и повторите публикацию.')
      return perform(id,'publish')
    })
  }
  function unpublishPageInBackend(id) { return run(id,() => perform(id,'unpublish')) }
  function setHomePageInBackend(id) {
    return run(id,async()=>{
      if (find(id)?.cmsConflict) throw new Error('Сначала разрешите конфликт версий.')
      if (find(id)?.cmsPending) return perform(id)
      await perform(id)
      if (cmsFingerprint(find(id))!==find(id).cmsBaseline) throw new Error('Сохраните новые правки перед назначением главной.')
      return perform(id,'setHome')
    })
  }
  function publishReviewedPage(id, reviewed) {
    if (inFlight.has(id)) return Promise.reject(new Error('Дождитесь завершения операции со страницей.'))
    return run(id, () => {
      const page = find(id)
      if (!page || page.backendId !== reviewed.id) throw new Error('Снова откройте предпросмотр страницы.')
      const pending = page.cmsPending
      if (pending && (pending.action !== 'publish' ||
          pending.payload.expected_revision !== reviewed.draft_revision ||
          pending.payload.expected_publication_version !== reviewed.publication.version)) {
        throw new Error('Сначала завершите предыдущую операцию в редакторе.')
      }
      return perform(id, 'publish', reviewed)
    })
  }
  async function getServerDraft(id) { return api.getPage(find(id).backendId) }
  async function acceptServerDraft(id) {
    const page = find(id), server = mapped(await getServerDraft(id))
    // UI must export first; accepting is an explicit replacement, never an automatic rebase.
    Object.assign(page,server,{id,cmsBaseline:cmsFingerprint(server),cmsConflict:false})
    delete page.cmsPending
    await durable()
  }
  async function deletePage(id) {
    const page = find(id)
    if (!page || page.cmsPending || inFlight.has(id)) throw new Error('Дождитесь завершения операции со страницей.')
    if (page.backendId) {
      if (page.backendStore !== 'cms-v1') throw new Error('Эта страница сохранена в прежнем хранилище.')
      try {
        await apiRequest('/cms/pages/' + page.backendId + '/', {method:'DELETE', body:JSON.stringify({
          expected_revision:page.draftRevision, expected_publication_version:page.publication?.version ?? 0
        })})
      } catch (error) {
        if (error.code !== 'page_not_found' || error.status !== 404) throw error
      }
    }
    pages.value = pages.value.filter(item => item.id !== id)
    if (currentPageId.value === id) currentPageId.value = pages.value[0]?.id ?? null
    if (await flushLocal() !== true) throw new Error('Не удалось сохранить обновлённый список на устройстве.')
  }
  return {publishReviewedPage,deletePage,saveStates,loadError,loadPagesFromBackend,savePageToBackend,publishPageInBackend,unpublishPageInBackend,setHomePageInBackend,getServerDraft,acceptServerDraft}
}
