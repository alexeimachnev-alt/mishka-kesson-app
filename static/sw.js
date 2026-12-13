// Service Worker ПК «МИШКА» — Android PWA (network-first, API не кэшируется)
const CACHE_NAME = 'mishka-pwa-v1';

self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // Никогда не кэшируем API-запросы, скачивание Excel/PDF и медиа
  if (url.pathname.startsWith('/api/')) return;
  event.respondWith(
    fetch(req).catch(() => caches.match(req))
  );
});
