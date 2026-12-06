// QA only: route all API/media requests to the disposable backend, including
// requests whose production proxy target was fixed at build time.
import {createServer} from 'node:http'
createServer(async(req,res)=>{
  try {
    const api = /^\/(?:api|media)(?:\/|$)/.test(req.url)
    const target = (api ? 'http://127.0.0.1:8008' : 'http://127.0.0.1:3014') + req.url
    const headers = {...req.headers}
    delete headers.host; delete headers.connection
    const chunks=[]
    for await (const chunk of req) chunks.push(chunk)
    const body=Buffer.concat(chunks)
    const upstream=await fetch(target,{method:req.method,headers,redirect:'manual',...(!['GET','HEAD'].includes(req.method)?{body}: {})})
    const outputHeaders=Object.fromEntries(upstream.headers)
    delete outputHeaders['transfer-encoding'];delete outputHeaders['content-encoding'];delete outputHeaders['content-length']
    outputHeaders['set-cookie']=upstream.headers.getSetCookie()
    res.writeHead(upstream.status,outputHeaders)
    res.end(Buffer.from(await upstream.arrayBuffer()))
  }catch{res.writeHead(502);res.end('QA unavailable')}
}).listen(3013,'127.0.0.1',()=>console.log('Disposable CMS preview: http://127.0.0.1:3013/builder'))
