// RAIA: abre na hora com a última versão salva e guarda a nova em segundo plano.
const V = 'raia-v2-1';
const BASE = self.registration.scope;
const url = p => new URL(p, BASE).href;
const PAGINA = url('./');
const SHELL = ['./', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/maskable-512.png',
  'icons/favicon-32.png', 'icons/apple-touch-icon.png', 'icons/atalho-semana.png', 'icons/atalho-plano.png', 'icons/atalho-sync.png'];
const DADOS = ['data.json', 'versao.json'];

self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const c = await caches.open(V);
    await c.addAll(SHELL.map(p => new Request(url(p), { cache: 'reload' })));
    for (const d of DADOS) {
      try { const r = await fetch(new Request(url(d), { cache: 'reload' })); if (r.ok) await c.put(url(d), r); } catch (_) {}
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k !== V) await caches.delete(k);
    await self.clients.claim();
  })());
});

const guarda = (k, r) => caches.open(V).then(c => c.put(k, r)).catch(() => {});

// Resposta do cache marcada, para o app saber que está sem internet.
async function marcada(r) {
  const h = new Headers(r.headers);
  h.set('x-raia-cache', '1');
  return new Response(await r.blob(), { status: 200, headers: h });
}

// Rede primeiro, guardando a cópia; sem internet, a última cópia salva.
function redePrimeiro(req, chave) {
  return fetch(req)
    .then(r => { if (r.ok) guarda(chave, r.clone()); return r; })
    .catch(() => caches.match(chave).then(r => (r ? marcada(r) : Response.error())));
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const u = new URL(req.url);
  const proprio = u.origin === location.origin;
  const nome = u.pathname.split('/').pop();

  // Treinos e número da versão: sempre da rede.
  if (proprio && DADOS.includes(nome)) {
    e.respondWith(redePrimeiro(req, url(nome)));
    return;
  }

  // Pedido explícito da versão nova da página (botão Recarregar).
  if (proprio && u.searchParams.has('fresca')) {
    e.respondWith(redePrimeiro(new Request(PAGINA, { cache: 'no-store' }), PAGINA));
    return;
  }

  // O app: abre do cache na hora e guarda a versão nova em segundo plano.
  if (req.mode === 'navigate') {
    const salvo = caches.match(PAGINA);
    e.respondWith(salvo.then(hit => hit || redePrimeiro(req, PAGINA)));
    e.waitUntil(salvo.then(hit => hit && fetch(PAGINA, { cache: 'no-store' })
      .then(r => (r.ok ? guarda(PAGINA, r) : null)).catch(() => {})));
    return;
  }

  // Ícones, manifest e fontes: cache primeiro.
  const fonte = u.hostname === 'fonts.googleapis.com' || u.hostname === 'fonts.gstatic.com';
  if (!(proprio && !u.search) && !fonte) return;
  e.respondWith(
    caches.match(req).then(hit => hit || fetch(req).then(r => {
      if (r.ok || r.type === 'opaque') guarda(req, r.clone());
      return r;
    }))
  );
});
