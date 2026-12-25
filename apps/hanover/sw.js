// The game's own shelf. The site stamps every file as new with every release, so a browser alone fetches all of it again (155 MB) and may mix two versions.
// Files lie in the cache 'hanover-files' as path?h=fingerprint; 'now' there is the list (files.json) of the version this device plays. The starter in index.html fills it; this only hands files out.
// Keep this file small and its format unchanged: a phone may run an old copy with a new game.
const NAME = 'hanover-files', base = new URL('./', self.location).pathname, NOW = base + 'now'; let A, big = Promise.resolve();
const shelf = () => caches.open(NAME), read = async () => { const r = await (await shelf()).match(NOW); return A = r ? await r.json() : null; };
const print = async b => [...new Uint8Array(await crypto.subtle.digest('SHA-1', b))].slice(0, 6).map(v => v.toString(16).padStart(2, '0')).join('');
self.addEventListener('install', () => self.skipWaiting()); self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('message', e => { if (e.data === 'read') e.waitUntil(read().then(a => e.ports[0]?.postMessage(a?.v || null), () => e.ports[0]?.postMessage(null))); });
// one file that is not on the shelf yet: what the browser still has if it is the right one, else from the site past every cache
async function bring(q, f, h, kb) {
  const c = await shelf(), k = base + f + '?h=' + h; let r = null, b = null;
  for (const past of [false, true]) { r = await (past ? fetch(k, { cache: 'no-store' }) : fetch(q)); if (!r.ok) return r; b = await r.arrayBuffer(); if (await print(b) === h) { const o = () => new Response(b, { headers: { 'content-type': r.headers.get('content-type') || 'application/octet-stream' } }); try { await c.put(k, o()); if (kb > 1000) { b = null; const m = await c.match(k); if (m) return m; return fetch(q); } } catch { /* the device is full: play without keeping it */ } return o(); } }
  return /\.(js|html)$/.test(f) ? new Response('another version', { status: 409 }) : new Response(b, { headers: { 'content-type': r.headers.get('content-type') || '' } });      // the site has moved on: code of two versions never runs together, a picture may
}
async function hand(q, f, nav) {
  if (nav || A === undefined) await read().catch(() => { A = null; }); const e = A?.files[f]; if (!e) return fetch(q);
  const m = await (await shelf()).match(base + f + '?h=' + e[0]); if (m) return m; if (nav) return fetch(q);
  if (e[1] < 1000) return bring(q, f, ...e); const w = big, r = (async () => { await w.catch(() => {}); return bring(q, f, ...e); })(); big = r; return r;      // large files one after the other: they are held in memory while they are checked
}
self.addEventListener('fetch', e => { const q = e.request, u = new URL(q.url), nav = q.mode === 'navigate'; if (q.method !== 'GET' || u.origin !== self.location.origin || !u.pathname.startsWith(base) || !nav && u.search || q.headers.has('range')) return; e.respondWith(hand(q, u.pathname.slice(base.length) || 'index.html', nav)); });
