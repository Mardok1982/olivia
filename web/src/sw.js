/* Tiene in memoria tutti i file del gioco, così la web app installata funziona anche senza internet.
   VERSIONE cambia a ogni modifica dei file: il telefono scarica la nuova versione e butta la vecchia. */
const VERSIONE = 'olivia-__VERSIONE__';
const FILE = __FILE__;

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSIONE).then(c => c.addAll(FILE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== VERSIONE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then(hit => hit || fetch(e.request)));
});
