const hashes={"vila-offline.html": "a440a3bdf3afeb910bd4754adb87afbb6dcec9ce436f236c178e0ba1cfdb9f43", "sede-3d.html": "ec05bd06e9c8d0939bdcb93462731ce568103c03163957914d2f94fda9ec0a5c", "vila-192.png": "d36bac739aea2da1d3892c7108dcde502e227199f4e3ba77e063518d786d7f0f", "vila-512.png": "9c41f3fa576745a3fc4cea88a0be669413615dbb0d1d73ed9e3a1e0a6415c6c4", "app.webmanifest": "daa923d72f21f2c05b2bab7b034d19d3d23b04f64625dc0fc2ee847abf7a3ef0", "supabase.js": "a867edbcfb029370aeec7223dd6180b560b621fbe3bc64c6584fb0369d1b7bce"};
const base=self.registration.scope;
const cacheName='vila-shell-'+"258a6beff0765f1f";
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
/* avisos no celular: mensagens do Zap da Vila */
self.addEventListener('push',event=>{
  let d={};try{d=event.data?event.data.json():{}}catch(e){d={body:event.data&&event.data.text()}}
  event.waitUntil(self.registration.showNotification(d.title||(d.app==='gest'?'Equipe Evolução Gestão':'Vila Evolução'),{body:d.body||'Você tem uma nova mensagem.',tag:d.tag||'vila',renotify:true,icon:new URL(d.app==='gest'?'gestao-192.png':'vila-192.png',base).href,badge:new URL(d.app==='gest'?'gestao-192.png':'vila-192.png',base).href,data:{chat:d.chat||'',open:d.open||'',app:d.app||''}}));
});
self.addEventListener('notificationclick',event=>{
  event.notification.close();const dd=event.notification.data||{},chat=dd.chat,open=dd.open,gest=dd.app==='gest';
  event.waitUntil((async()=>{const list=await self.clients.matchAll({type:'window',includeUncontrolled:true});for(const c of list){if(c.url.startsWith(base)&&c.url.includes('/gestao')===gest){c.postMessage({vilaChat:chat,vilaOpen:open});return c.focus()}}const q=chat?'chat='+encodeURIComponent(chat):open?'open='+encodeURIComponent(open):'';return self.clients.openWindow(gest?base+'gestao/?app=gestao'+(q?'&'+q:''):base+(q?'?'+q:''))})());
});
