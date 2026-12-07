// Read-only local proxy: exposes a disposable harness without rebuilding product routes.
import {createServer} from 'node:http'
import {readFile} from 'node:fs/promises'
createServer(async(req,res)=>{
  if(!['GET','HEAD'].includes(req.method)){res.writeHead(405);res.end();return}
  try {
    if(req.url==='/__qa-sections.html'){
      res.setHeader('Content-Type','text/html; charset=utf-8')
      res.end(await readFile(new URL('../.output/public/__qa-sections.html',import.meta.url)));return
    }
    const upstream=await fetch('http://127.0.0.1:3009'+req.url,{redirect:'manual'})
    res.writeHead(upstream.status,{'Content-Type':upstream.headers.get('content-type') || 'application/octet-stream'})
    res.end(Buffer.from(await upstream.arrayBuffer()))
  } catch {res.writeHead(502);res.end('Preview unavailable')}
}).listen(3010,'127.0.0.1',()=>console.log('Read-only preview: http://127.0.0.1:3010/__qa-sections.html'))
