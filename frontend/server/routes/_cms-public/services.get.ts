export default defineEventHandler(async event=>{
  setHeader(event,'Cache-Control','no-store')
  const raw=getQuery(event),q=typeof raw.q==='string'?raw.q:'',category=typeof raw.category==='string'?raw.category:'',offset=typeof raw.offset==='string'?raw.offset:'0'
  const location=typeof raw.location==='string'?raw.location:''
  const conditions=typeof raw.conditions==='string'?raw.conditions:''
  if(!['','oms','paid'].includes(conditions) || Object.values(raw).some(value=>typeof value!=='string') || q.length>200 || category.length>100 || (location && !/^[0-9a-f]{32}$/.test(location)) || !/^\d{1,6}$/.test(offset)||Number(offset)>100000)throw createError({statusCode:400,statusMessage:'Invalid catalog query'})
  try{
    const config=useRuntimeConfig(event)
    const data:any=await $fetch(config.djangoApiOrigin.replace(/\/$/,'')+'/api/public/services/',{query:{q,category,location,offset,conditions},timeout:5000,retry:0,headers:{Accept:'application/json'}})
    if(!Array.isArray(data.items)||!Array.isArray(data.categories)||!Number.isInteger(data.total))throw Error('Invalid public catalog')
    if(data.items.some((row:any)=>typeof row.title!=='string'||!/^\/services\/[a-z0-9]+(?:-[a-z0-9]+)*\/$/.test(row.path)))throw Error('Invalid public path')
    return data
  }catch{throw createError({statusCode:503,statusMessage:'Published services unavailable'})}
})
