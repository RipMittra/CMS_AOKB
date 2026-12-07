import http from 'node:http'
import { readFile } from 'node:fs/promises'

// Isolated test origin for migration fixtures. All application requests use
// the real production server, including its IndexedDB implementation.
const server = http.createServer(async (request, response) => {
  if (request.url === '/qa-local-database.js') {
    response.setHeader('Content-Type', 'text/javascript; charset=utf-8')
    response.end(await readFile(new URL('../app/shared/localDraftDatabase.js', import.meta.url)))
    return
  }
  if (request.url === '/qa-local-storage.html') {
    response.setHeader('Content-Type', 'text/html; charset=utf-8')
    response.end(await readFile(new URL('./fixtures/local-storage.html', import.meta.url)))
    return
  }
  const upstream = http.request({ hostname: '127.0.0.1', port: 3007,
    path: request.url, method: request.method, headers: request.headers }, result => {
    response.writeHead(result.statusCode, result.headers)
    result.pipe(response)
  })
  upstream.on('error', () => { response.statusCode = 502; response.end('Production server unavailable') })
  request.pipe(upstream)
})
server.listen(3008, '127.0.0.1', () => console.log('Storage QA http://127.0.0.1:3008/qa-local-storage.html'))
