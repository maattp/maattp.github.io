// Solitaire service worker: the whole game is this shell, so it plays offline.
// Same contract as solar/sw.js: answer from cache, then revalidate by URL with
// cache:'no-cache' (WebKit rejects refetching a navigation-mode Request), so an
// update shows on the next launch.
const CACHE = 'solitaire-v2';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icon-180.png', './icon-192.png', './icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL.map(u => new Request(u, { cache: 'no-cache' })))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('solitaire-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const url = new URL(e.request.url);
  if (url.origin !== self.location.origin) return;
  url.search = '';
  const cached = caches.open(CACHE).then(c => c.match(url.href));
  const refresh = cached.then(hit => fetch(url.href, { cache: 'no-cache' }).then(res => {
    if (res.ok) { const copy = res.clone(); return caches.open(CACHE).then(c => c.put(url.href, copy)).then(() => res); }
    return hit || res;
  }).catch(() => hit || Response.error()));
  e.waitUntil(refresh);
  e.respondWith(cached.then(hit => hit || refresh));
});
