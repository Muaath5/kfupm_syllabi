'use strict';
// Offline support. Static assets are served from cache first; pages and exam data try the network
// first and fall back to what this device has already visited. Nothing personal is stored here.
const VERSION = '__VERSION__';
const CACHE = `kfupm-site-${VERSION}`;
const RUNTIME = 'kfupm-pages';
const CORE = __CORE__;
const MAX_RUNTIME = 300;

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => Promise.allSettled(CORE.map(path => cache.add(new Request(new URL(path, self.registration.scope), {cache: 'reload'}))))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(names => Promise.all(names.filter(name => name.startsWith('kfupm-site-') && name !== CACHE).map(name => caches.delete(name)))).then(() => self.clients.claim()));
});

async function trim(cache) {
  const keys = await cache.keys();
  await Promise.all(keys.slice(0, Math.max(keys.length - MAX_RUNTIME, 0)).map(key => cache.delete(key)));
}
const immutable = url => /\/assets\/(?:[^/]+\.[0-9a-f]{16}\.(?:css|js)|vendor\/|fonts\/)/.test(url.pathname) || /\/assets\/[^/]+\.png$/.test(url.pathname);

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || url.pathname.endsWith('/sw.js')) return;
  if (immutable(url)) {
    event.respondWith(caches.match(request).then(hit => hit || fetch(request).then(async response => {
      if (response.ok) (await caches.open(CACHE)).put(request, response.clone());
      return response;
    })));
    return;
  }
  event.respondWith(fetch(request).then(async response => {
    if (response.ok && response.type === 'basic') {
      const cache = await caches.open(RUNTIME);
      await cache.put(request, response.clone());
      trim(cache);
    }
    return response;
  }).catch(async () => (await caches.match(request)) || (await caches.match(request, {ignoreSearch: true})) || Response.error()));
});
