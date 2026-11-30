/* Offline cache for airatlas.cc (Europe page).
   - The page itself and the daily files (forecast, stations, fires): network first, cached copy when offline.
   - Map data (b/, d1/, d2/, d3/, st/, fires/, lib/, meta, health...): served from the cache at once and refreshed in the
     background, so repeat visits open instantly and pick up new data on the next visit.
   - Satellite photos (never change once published): cache first. */
const V = 'airatlas-v1';
const DAILY = /(live|stations_now|fires_now)\.json$/;
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('airatlas-') && k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const r = e.request; if (r.method !== 'GET') return;
  const u = new URL(r.url), same = u.origin === location.origin, photo = u.hostname === 'img.airatlas.cc' || u.hostname === 'img.airmaps.earth';
  if (!same && !photo) return;
  if (same && (u.pathname.endsWith('/') || u.pathname.endsWith('.html') || DAILY.test(u.pathname))) {
    e.respondWith(fetch(r).then(res => { if (res.ok) { const c = res.clone(); caches.open(V).then(x => x.put(r, c)); } return res; })
      .catch(() => caches.match(r).then(h => h || caches.match('./'))));
    return;
  }
  if (photo) {
    e.respondWith(caches.open(V).then(c => c.match(r).then(h => h || fetch(r).then(res => { if (res.ok) c.put(r, res.clone()); return res; }))));
    return;
  }
  e.respondWith(caches.open(V).then(async c => {
    const h = await c.match(r);
    const net = fetch(r).then(res => { if (res.ok) c.put(r, res.clone()); return res; }).catch(() => h);
    if (h) { e.waitUntil(net); return h; }
    return net;
  }));
});
