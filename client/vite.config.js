import { fileURLToPath, URL } from 'node:url'
import { svelte } from '@sveltejs/vite-plugin-svelte'
import { defineConfig } from 'vite'

function rewriteEnglishHtml(req) {
  const raw = req.url || '/'
  const queryIndex = raw.indexOf('?')
  const pathname = queryIndex === -1 ? raw : raw.slice(0, queryIndex)
  const search = queryIndex === -1 ? '' : raw.slice(queryIndex)
  if (pathname === '/en' || pathname === '/en/' || pathname.startsWith('/en/')) {
    req.url = `/en/index.html${search}`
  }
}

export default defineConfig({
  plugins: [
    svelte(),
    {
      name: 'galaxy-locale-html',
      configureServer(server) {
        server.middlewares.use((req, _res, next) => {
          rewriteEnglishHtml(req)
          next()
        })
      },
      configurePreviewServer(server) {
        server.middlewares.use((req, _res, next) => {
          rewriteEnglishHtml(req)
          next()
        })
      },
    },
  ],
  resolve: {
    conditions: ['browser'],
  },
  assetsInclude: ['**/*.glb'],
  build: {
    // three.js is isolated in its own vendor chunk (~640 kB minified)
    chunkSizeWarningLimit: 700,
    rollupOptions: {
      input: {
        main: fileURLToPath(new URL('./index.html', import.meta.url)),
        en: fileURLToPath(new URL('./en/index.html', import.meta.url)),
      },
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/three')) return 'three'
        },
      },
    },
  },
  test: {
    environment: 'jsdom',
  },
})
