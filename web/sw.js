/* On Numara offline support: network first, last good copy when offline. */
const CACHE='on-numara-__BUILD__';
const CORE=['./','index.html','predict.js','app.js','mc-worker.js','state.json','manifest.webmanifest','icon.svg'];
self.addEventListener('install',event=>{
  event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(CORE.map(u=>new Request(u,{cache:'reload'})))));
});
self.addEventListener('message',event=>{ if(event.data&&event.data.type==='SKIP_WAITING')self.skipWaiting(); });
self.addEventListener('activate',event=>{
  event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('on-numara-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));
});
self.addEventListener('fetch',event=>{
  const req=event.request;
  if(req.method!=='GET')return;
  const url=new URL(req.url);
  if(url.origin!==self.location.origin)return;
  if(url.pathname.endsWith('.xlsx'))return;
  const fresh=(req.mode==='navigate'||url.pathname.endsWith('.json'))?fetch(req,{cache:'no-cache'}):fetch(req);
  event.respondWith(fresh.then(res=>{
    if(res.ok&&res.type==='basic'){const copy=res.clone();caches.open(CACHE).then(cache=>cache.put(req,copy));}
    return res;
  }).catch(()=>caches.match(req,{ignoreSearch:true}).then(hit=>{\n    const cached=hit||(req.mode==='navigate'?null:null);\n    if(cached){ const headers=new Headers(cached.headers); headers.set('X-On-Numara-Offline','true'); return new Response(cached.body,{status:cached.status,statusText:cached.statusText,headers}); }\n    if(req.mode==='navigate')return caches.match('index.html').then(page=>{ if(!page)return Response.error(); const headers=new Headers(page.headers); headers.set('X-On-Numara-Offline','true'); return new Response(page.body,{status:page.status,statusText:page.statusText,headers}); });\n    return Response.error();\n  })));
});
