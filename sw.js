// Service worker: keeps the app shell and the video index available offline-first,
// and refreshes them from the network in the background.
const CACHE = 'asv-v12';
const DATA = 'asv-data'; // the page keeps its own saved copy of data.json here
const SHELL = ['./', './index.html', './comments.js', './manifest.webmanifest', './icons/icon-192.png', './icons/icon-512.png', './icons/favicon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE && k !== DATA).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return; // YouTube, Facebook, thumbnails go straight to the network
  if (url.pathname.endsWith('/data.json')) return; // the page saves and refreshes the video list itself
  // Network first (so updates show up), cache as fallback when offline
  e.respondWith(
    fetch(e.request).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }
      return res;
    }).catch(() => caches.match(e.request, { ignoreSearch: true }).then(r => r || caches.match('./index.html')))
  );
});
