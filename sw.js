/* Garde une copie des fichiers du site sur le téléphone : plus rapide aux visites suivantes, et utilisable sans réseau
   (site publié en https, par ex. GitHub Pages ; sans effet quand on ouvre index.html par double-clic).
   - gros fichiers de données versionnés (relief.js?v=…, routes, sentiers…) et three.js : copie gardée servie tout de suite,
     mise à jour en arrière-plan ;
   - le reste (pages, data.js, pistes) : réseau d'abord (2,5 s au plus si une copie existe), sinon copie gardée. */
const C="montain-map-v1.2h",IGN="montain-ign";
/* appli installée : les fichiers de base sont gardés dès l'installation, pour s'ouvrir même sans réseau */
const BASE=["./","index.html","data.js","domaines.js","fond-sites.js","manifest.webmanifest",
 "icones/epingle-192.png","icones/epingle-512.png","icones/epingle-apple-touch.png","icones/epingle-favicon-32.png",
 "accueil/montblanc-or.svg","accueil/savoie-aube.svg","icones/epingle-masque-192.png","icones/epingle-masque-512.png","accueil/3vallees-aube.svg","accueil/7laux-aube.svg","accueil/sybelles-aube.svg","accueil/carte-nuit.jpg"];
self.addEventListener("install",e=>e.waitUntil(caches.open(C).then(c=>Promise.all(BASE.map(u=>c.add(u).catch(()=>{})))).then(()=>self.skipWaiting())));
self.addEventListener("activate",e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith("montain-map-")&&k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
const put=(req,r)=>{if(r&&r.ok){const c=r.clone();caches.open(C).then(k=>k.put(req,c))}return r};
/* plans officiels gardés sur le téléphone par l'utilisateur (cache « montain-plans », rempli par index.html) :
   une image de plan venant du site d'une station est servie depuis cette copie quand elle existe (lecture sans réseau) */
const PL="montain-plans",DOM="montain-dom";
/* « Partager → Montain.map » (share_target du manifeste) : le plan reçu est rangé, puis l'appli s'ouvre et le garde hors ligne */
self.addEventListener("fetch",e=>{const req=e.request,u=new URL(req.url);
 if(req.method==="POST"&&u.origin===location.origin&&u.pathname.endsWith("/partage-plan")){e.respondWith((async()=>{
  try{const fd=await req.formData(),f=fd.getAll("plan").find(x=>x&&x.size);if(f){const c=await caches.open("montain-partage");await c.put("partage-plan",new Response(f,{headers:{"content-type":f.type||"application/octet-stream","x-nom":encodeURIComponent(f.name||"plan")}}))}}catch(_){}
  return Response.redirect("./?partage=plan",303)})());return}
 if(req.method!=="GET")return;
 /* fond de carte IGN (Géoplateforme) : morceaux de carte gardés (« montain-ign », jamais vidé par une nouvelle version, 8 000 au plus), servis sans réseau */
 if(u.hostname==="data.geopf.fr"&&u.pathname.startsWith("/wmts")){e.respondWith(caches.open(IGN).then(async c=>{const hit=await c.match(req.url);if(hit)return hit;const r=await fetch(req);if(r&&r.ok){c.put(req.url,r.clone());if(Math.random()<.02)e.waitUntil(c.keys().then(k=>Promise.all(k.slice(0,Math.max(0,k.length-8000)).map(x=>c.delete(x)))))}return r}));return}
 if(u.origin!==location.origin){if(req.destination==="image")e.respondWith(caches.open(PL).then(c=>c.match(req.url)).then(hit=>hit||fetch(req)).catch(()=>fetch(req)));return}
 /* domaines et zones déjà ouverts (pistes-<id>.js, zones/<id>.js) : réserve « montain-dom », gardée d'une version à l'autre,
    servie tout de suite (sans réseau aussi) puis rafraîchie en arrière-plan */
 if(/\/(pistes-[a-z0-9]+\.js|zones\/[a-z0-9-]+\.js)$/.test(u.pathname)){
  const key=u.origin+u.pathname;e.respondWith(caches.open(DOM).then(async c=>{const hit=await c.match(key),net=fetch(req).then(r=>{if(r&&r.ok)c.put(key,r.clone());return r});if(hit){e.waitUntil(net.catch(()=>{}));return hit}return net}));return}
 if(u.searchParams.has("v")||u.pathname.includes("/lib/")){
  e.respondWith(caches.match(req).then(hit=>{const net=fetch(req).then(r=>put(req,r));if(hit){e.waitUntil(net.catch(()=>{}));return hit}
   /* sans réseau : copie d'une autre version (carte 3D gardée hors ligne, « montain-hl ») */
   return net.catch(()=>caches.match(req,{ignoreSearch:true}).then(h=>h||Promise.reject(new Error("hors ligne"))))}));return}
 /* réseau d'abord, mais pas plus de 2,5 s quand une copie existe : avec un réseau faible, l'appli s'ouvre avec la copie
    (sinon l'écran de démarrage restait figé), et la nouvelle version se télécharge en arrière-plan pour la prochaine ouverture */
 e.respondWith((async()=>{const net=fetch(req).then(r=>put(req,r)),hit=await caches.match(req)||(req.mode==="navigate"&&/(\/|index\.html)$/.test(u.pathname)?await caches.match("index.html"):null);if(!hit)return net;
  const r=await Promise.race([net.catch(()=>null),new Promise(ok=>setTimeout(()=>ok(null),2500))]);
  if(r&&r.ok)return r;e.waitUntil(net.catch(()=>{}));return hit})())});
