#!/usr/bin/env node
import { createReadStream, existsSync, statSync } from 'node:fs'
import { createServer } from 'node:http'
import { extname, join, normalize, resolve, sep } from 'node:path'
const distDir = resolve(process.cwd(), 'dist')
const port = Number(process.env.PORT || 3000)

const MIME = {
  '.css': 'text/css; charset=utf-8',
  '.gif': 'image/gif',
  '.glb': 'model/gltf-binary',
  '.html': 'text/html; charset=utf-8',
  '.ico': 'image/x-icon',
  '.jpeg': 'image/jpeg',
  '.jpg': 'image/jpeg',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.map': 'application/json; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.txt': 'text/plain; charset=utf-8',
  '.wasm': 'application/wasm',
  '.webp': 'image/webp',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.xml': 'application/xml; charset=utf-8',
}

export function resolveDistFile(urlPath, root = distDir) {
  const decoded = decodeURIComponent((urlPath || '/').split('?')[0] || '/')
  const relative = decoded.replace(/^\/+/, '')
  const english = decoded === '/en' || decoded === '/en/' || decoded.startsWith('/en/')
  const fallback = english ? 'en/index.html' : 'index.html'
  const candidates = []

  if (relative && !relative.endsWith('/')) candidates.push(relative)
  if (relative.endsWith('/')) candidates.push(`${relative}index.html`)
  if (english) candidates.push('en/index.html')
  candidates.push(fallback)

  for (const candidate of candidates) {
    const absolute = resolve(root, normalize(candidate))
    if (!absolute.startsWith(root + sep) && absolute !== root) continue
    if (existsSync(absolute) && statSync(absolute).isFile()) return absolute
  }

  return join(root, fallback)
}

const server = createServer((req, res) => {
  const filePath = resolveDistFile(req.url || '/')
  const type = MIME[extname(filePath).toLowerCase()] || 'application/octet-stream'
  res.writeHead(200, {
    'Content-Type': type,
    'Cache-Control': 'no-cache, must-revalidate',
  })
  createReadStream(filePath).pipe(res)
})

const startedDirectly = Boolean(process.argv[1]?.replaceAll('\\', '/').endsWith('serve-dist.mjs'))
if (startedDirectly) {
  server.listen(port, '0.0.0.0', () => {
    console.log(`galaxy-map client on ${port}`)
  })
}
