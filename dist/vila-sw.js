const hashes={"vila-offline.html": "b890af23ba79e6561ef04b97a84cde19dfe34eab7aadc2b33b9303eef3d43fd0", "vila-192.png": "0ae8fcecf1781560545e666349a0e6f7f098fbde938e34d11cc3fc92faebc009", "vila-512.png": "de0399841cafe0cefdb4bef1b85f8d19e0f49084f2196cc263bb66313835bde4", "app.webmanifest": "a69e4190be9b7cb87cd590a391273dcd8bf97c1e91185582ee4f92d301442e91", "supabase.js": "a867edbcfb029370aeec7223dd6180b560b621fbe3bc64c6584fb0369d1b7bce"};
const base=self.registration.scope;
const cacheName='vila-shell-'+"366ef20a2a8f2b4d";
const assetURLs=new Map(Object.entries(hashes).map(([file,hash])=>[new URL(file,base).href,hash]));
self.addEventListener('install',event=>event.waitUntil((async()=>{
  const cache=await caches.open(cacheName);
  try {
    for (const [url,expected] of assetURLs) {
      const r=await fetch(url,{cache:'reload',credentials:'same-origin',redirect:'error'});
      if (!r.ok) throw Error('Arquivo indisponível');
      const bytes=await r.arrayBuffer();
      const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),n=>n.toString(16).padStart(2,'0')).join('');
      if (digest!==expected) throw Error('Conteúdo diferente da versão publicada');
      await cache.put(url,new Response(bytes,{headers:{'Content-Type':r.headers.get('Content-Type')||'application/octet-stream'}}));
    }
  } catch(e) { await caches.delete(cacheName); throw e; }
  await self.skipWaiting();
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
  for(const name of await caches.keys()) if(name.startsWith('vila-shell-') && name!==cacheName) await caches.delete(name);
  await self.clients.claim();
})()));
self.addEventListener('fetch',event=>{
  const req=event.request;
  if(req.method!=='GET') return;
  const url=new URL(req.url);
  if(url.origin!==self.location.origin||url.search) return;
  const home=url.href===base || url.href===new URL('index.html',base).href;
  if(home && req.mode==='navigate') {
    event.respondWith(fetch(req).catch(async()=>{
      const copy=await caches.match(new URL('vila-offline.html',base).href,{cacheName});
      return copy || Response.error();
    }));
  } else if(assetURLs.has(url.href)) {
    event.respondWith(caches.match(req,{cacheName}).then(copy=>copy||fetch(req)));
  }
});
