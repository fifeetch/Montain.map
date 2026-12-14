/* Garde une copie des fichiers du site sur le téléphone : plus rapide aux visites suivantes, et utilisable sans réseau
   (site publié en https, par ex. GitHub Pages ; sans effet quand on ouvre index.html par double-clic).
   - gros fichiers de données versionnés (relief.js?v=…, routes, sentiers…) et three.js : copie gardée servie tout de suite,
     mise à jour en arrière-plan ;
   - le reste (pages, data.js, pistes) : réseau d'abord, copie gardée si pas de réseau. */
const C="montain-map-v1.1b";
/* appli installée : les fichiers de base sont gardés dès l'installation, pour s'ouvrir même sans réseau */
const BASE=["./","index.html","data.js","pistes-3vallees.js","pistes-7laux.js","pistes-sybelles.js","fond-sites.js","manifest.webmanifest",
 "icones/icone-192.png","icones/icone-512.png","icones/apple-touch-icon.png","icones/favicon-32.png",
 "accueil/savoie-aube.svg","accueil/3vallees-aube.svg","accueil/7laux-aube.svg","accueil/sybelles-aube.svg","accueil/carte-nuit.jpg"];
self.addEventListener("install",e=>e.waitUntil(caches.open(C).then(c=>Promise.all(BASE.map(u=>c.add(u).catch(()=>{})))).then(()=>self.skipWaiting())));
self.addEventListener("activate",e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith("montain-map-")&&k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
const put=(req,r)=>{if(r&&r.ok){const c=r.clone();caches.open(C).then(k=>k.put(req,c))}return r};
self.addEventListener("fetch",e=>{const req=e.request,u=new URL(req.url);if(req.method!=="GET"||u.origin!==location.origin)return;
 if(u.searchParams.has("v")||u.pathname.includes("/lib/")){
  e.respondWith(caches.match(req).then(hit=>{const net=fetch(req).then(r=>put(req,r));if(hit){e.waitUntil(net.catch(()=>{}));return hit}return net}));return}
 e.respondWith(fetch(req).then(r=>put(req,r)).catch(()=>caches.match(req)))});
