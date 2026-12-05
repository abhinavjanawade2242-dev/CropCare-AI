const CACHE_NAME = 'cropcare-ai-v7'
const APP_SHELL = [
  '/',
  '/index.html',
  '/detect',
  '/library',
  '/history',
  '/guide',
  '/logo-icon.png',
  '/logo-192.png',
  '/logo-512.png',
  '/logo-maskable.png',
  '/manifest.webmanifest',
  '/data/treatments_offline.json',
]

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL)).catch(() => {})
  )
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  )
  self.clients.claim()
})

self.addEventListener('fetch', (event) => {
  const { request } = event
  if (request.method !== 'GET') return

  const url = new URL(request.url)
  // Never intercept Vite dev/HMR assets
  if (
    url.pathname.startsWith('/src/') ||
    url.pathname.startsWith('/@') ||
    url.pathname.startsWith('/node_modules/')
  ) {
    return
  }

  // SPA navigation fallback so installed PWA works offline on deep routes (/detect, /library, etc.)
  if (request.mode === 'navigate' && url.origin === self.location.origin) {
    event.respondWith(
      fetch(request)
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone()
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy))
          }
          return res
        })
        .catch(() => caches.match(request).then((cached) => cached || caches.match('/index.html') || caches.match('/')))
    )
    return
  }

  // Network-first with cache fallback for offline support (including ONNX & ORT assets)
  if (
    url.origin === self.location.origin ||
    url.pathname.startsWith('/supported-classes') ||
    url.pathname.startsWith('/treatments/') ||
    url.pathname.startsWith('/data/') ||
    url.pathname.startsWith('/models/') ||
    url.pathname.startsWith('/ort/')
  ) {
    event.respondWith(
      fetch(request)
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone()
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy))
          }
          return res
        })
        .catch(() => caches.match(request))
    )
  }
})
