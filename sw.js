const V = 'raia-v1';
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'data.json', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/maskable-512.png'];
const DATA = new URL('data.json', self.registration.scope).href;

self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

const guarda = (chave, res) => caches.open(V).then(c => c.put(chave, res));

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const u = new URL(req.url);
  const proprio = u.origin === location.origin;

  // Dados: sempre da rede; sem internet, a última cópia salva.
  if (proprio && u.pathname.endsWith('/data.json')) {
    e.respondWith(
      fetch(req).then(r => { if (r.ok) guarda(DATA, r.clone()); return r; })
        .catch(() => caches.match(DATA))
    );
    return;
  }

  // Tela do app: rede primeiro, para pegar versões novas.
  if (proprio && (req.mode === 'navigate' || u.pathname.endsWith('/') || u.pathname.endsWith('.html'))) {
    e.respondWith(
      fetch(req).then(r => { if (r.ok) guarda(req, r.clone()); return r; })
        .catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || caches.match('./')))
    );
    return;
  }

  // Ícones, manifest e fontes: cache primeiro.
  const fonte = u.hostname === 'fonts.googleapis.com' || u.hostname === 'fonts.gstatic.com';
  if (!proprio && !fonte) return;
  e.respondWith(
    caches.match(req).then(hit => hit || fetch(req).then(r => {
      if (r.ok || r.type === 'opaque') guarda(req, r.clone());
      return r;
    }))
  );
});
