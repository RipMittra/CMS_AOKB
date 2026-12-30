export default defineEventHandler(async event => {
  setHeader(event,'Cache-Control','no-store')
  const raw = getQuery(event).path
  if (typeof raw !== 'string' || raw.length > 1024 || !raw.startsWith('/')) throw createError({statusCode:404,statusMessage:'Page not found'})
  const path = raw === '/' ? '/' : raw.toLowerCase().replace(/\/$/,'') + '/'
  if (!/^\/(?:[a-z0-9]+(?:-[a-z0-9]+)*\/)*$/.test(path)) throw createError({statusCode:404,statusMessage:'Page not found'})
  const config = useRuntimeConfig(event)
  try {
    // Fixed public endpoint; deliberately do not forward cookies or authorization.
    const page:any = await $fetch(`${config.djangoApiOrigin.replace(/\/$/,'')}/api/public/pages/resolve/`,{
      query:{path},timeout:5000,retry:0,headers:{Accept:'application/json'},
    })
    if (page?.path !== path || typeof page.title !== 'string' || page.content?.schemaVersion !== 2 || !Array.isArray(page.content.blocks)) throw new Error('Invalid publication')
    return {id:page.id,title:page.title,path:page.path,content:page.content,
      breadcrumbs:page.breadcrumbs,
      seo_title:page.seo_title || '',seo_description:page.seo_description || '',
      publication_version:page.publication_version,published_at:page.published_at}
  } catch(error:any) {
    const status=error.statusCode || error.status || error.response?.status
    if (status===404 || status===400) throw createError({statusCode:404,statusMessage:'Page not found'})
    throw createError({statusCode:503,statusMessage:'Published page temporarily unavailable'})
  }
})
