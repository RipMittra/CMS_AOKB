// Read-only, loopback-only acceptance server. No mutation requests are proxied.
import {createServer} from 'node:http'
import {readFile} from 'node:fs/promises'
createServer(async(req,res)=>{
  if(!['GET','HEAD'].includes(req.method)){res.writeHead(405).end();return}
  try {
    if(req.url==='/__qa-contacts-navigation.html'){
      res.writeHead(200,{'content-type':'text/html; charset=utf-8'})
      res.end(await readFile(new URL('../.output/public/__qa-contacts-navigation.html',import.meta.url)));return
    }
    const upstream=await fetch('http://127.0.0.1:3022'+req.url,{redirect:'manual'})
    res.writeHead(upstream.status,{'content-type':upstream.headers.get('content-type')||'application/octet-stream',...(upstream.headers.get('location')?{location:upstream.headers.get('location')}:{})})
    res.end(Buffer.from(await upstream.arrayBuffer()))
  }catch{res.writeHead(502).end('Acceptance preview unavailable')}
}).listen(3023,'127.0.0.1',()=>console.log('Read-only acceptance: http://127.0.0.1:3023/__qa-contacts-navigation.html'))
